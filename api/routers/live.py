"""WebSocket /api/live (docs/api_design.md §4.9, D51, D52, D53 (2), (6)): one live analysis session per socket.

Handshake, before accept. SessionGuard (api/session_guard.py) passes WebSocket scopes through, so the route
checks them itself, in this order: Origin (403 origin_not_allowed), then the session (401 session_expired), with
a store error answered 500 internal_error. A refusal is an HTTP denial response in the §6 shape when the server
offers the "websocket.http.response" extension (uvicorn --ws websockets-sansio, deploy/api.Dockerfile);
otherwise the socket is closed before accept, which the server answers with HTTP 403.

After accept:
- Admission: at most live_sessions_max (L) sessions per API process (LiveAdmission, app.state.live_admission),
  checked right after accept; a full count answers analysis_unavailable and closes 1013. The slot is released
  on every exit (finally).
- Start: the first message must be a valid start (api/live_protocol.py LiveSession). The pool's analyzer must
  be ready and not the mock (L1-R2: no window_update is ever built from mock values): otherwise
  analysis_unavailable, 1013. The deployed policy is copied once into a LivePolicy; then ready is sent. The
  live_ session ID exists from ready on; errors before it carry session_id null and write no record.
- Streaming: a receiver task reads client messages (never waiting for a worker) and queues complete windows;
  a scorer task takes them one at a time: the session re-check (current_session, counts as activity), a pool
  slot waited for up to analysis_timeout_s, run_window, then window_update and trend. A window counts as
  waiting (live_window_backlog, enforced by LiveSession) until it holds a worker. Only one task sends at a
  time: the scorer while it runs, the coordinator once both tasks are stopped.
- Limits: live_idle_timeout_s runs from accept, reset by each non-empty audio message, and stops at stop;
  live_max_session_s is stream time (WindowAssembler). There is no wall-clock cap.
- End: the first cause wins. stop ends with final and close 1000 once every queued window is answered; an
  error sends one §4.9 error and closes with its code; a client disconnect (or the handler being cancelled,
  as at server shutdown) sends nothing. The window in flight is cancelled (the pool kills and replaces its
  worker) and waiting windows are discarded.
- Record: one live_session row (schema 0003) for every session that reached ready, on every end path, written
  in a task shielded from the handler's cancellation; a failed write is logged, never sent to the client. The
  task is held in app.state.live_writes (asyncio keeps only weak references to tasks) until it is done, and the
  lifespan shutdown awaits the pending ones before it closes the pool and the database (finish_record_writes).

Logged: one event when ready is sent and one at the end (session ID, account ID, sample rate, window counts,
end reason, latency p50/p95/max). Never logged: the client address, the vsd_session cookie or its hash, audio,
or any window value or result.
"""
from __future__ import annotations

import asyncio
import functools
import logging
from dataclasses import dataclass

import numpy as np
from fastapi import APIRouter, WebSocket
from starlette.concurrency import run_in_threadpool
from starlette.datastructures import Headers
from starlette.responses import JSONResponse
from starlette.websockets import WebSocketDisconnect

from api.analyzer import AnalyzerUnavailable
from api.errors import HTTP_ERRORS, INTERNAL, error_body
from api.live_protocol import (CLOSE_NORMAL, LiveAggregator, LiveError, LiveLimits, LivePolicy, LiveSession,
                               LiveWindow, Phase, error_message, new_live_session_id, ready_message)
from api.pool import AnalyzerFailed, PoolBusy, PoolUnavailable, WorkerLost
from api.repository import ActiveSession, LiveSessionRecord
from api.routers.status import utc_now_iso
from api.session_guard import ERRORS, STATE_KEY, STORE_ERRORS, current_session

log = logging.getLogger("api")

router = APIRouter()

DENIAL_EXTENSION = "websocket.http.response"

# Refusal code -> (HTTP status, fixed message).
REFUSALS = {
    "origin_not_allowed": ERRORS["origin_not_allowed"],
    "session_expired": (401, HTTP_ERRORS[401][1]),
    INTERNAL[0]: (500, INTERNAL[1]),
}

# §4.9 error code -> live_session.end_reason (schema 0003). Codes that only occur before ready (unsupported_audio)
# never reach a record; the protocol faults after ready and anything unexpected are "error".
END_REASONS = {
    "live_idle_timeout": "idle_timeout",
    "live_too_long": "too_long",
    "live_overloaded": "overloaded",
    "analysis_unavailable": "unavailable",
    "analysis_timeout": "timeout",
    "session_expired": "session_expired",
    "invalid_request": "error",
    "unsupported_audio": "error",
    "message_too_large": "error",
    INTERNAL[0]: "error",
}
STOPPED = "stopped"
DISCONNECTED = "disconnected"
_STOP = object()  # queued after the last window of a stopped stream


class LiveAdmission:
    """At most limit open live sessions in this process (L, D53 (2)). The check and the increment run with no
    await between them, on the event-loop thread."""

    def __init__(self, limit: int):
        self.limit = limit
        self.open = 0

    def try_enter(self) -> bool:
        if self.open >= self.limit:
            return False
        self.open += 1
        return True

    def leave(self) -> None:
        if self.open <= 0:
            raise RuntimeError("a live session left twice")
        self.open -= 1


def latency_summary_ms(latencies_s: list[float]) -> tuple[int, int, int] | tuple[None, None, None]:
    """(p50, p95, max) in integer milliseconds, rounded like processing_ms; (None, None, None) for no window.
    The percentiles use linear interpolation between closest ranks (NumPy's default, "type 7"), the method of
    tools/loadtest/results.py percentile(), so session latencies and load-test latencies are comparable."""
    if not latencies_s:
        return None, None, None
    ms = [value * 1000 for value in latencies_s]
    return (round(float(np.percentile(ms, 50))), round(float(np.percentile(ms, 95))), round(max(ms)))


def _record_write_done(writes: set, task: asyncio.Task) -> None:
    """Done-callback of a record-write task: drop it from the set; log an exception it raised (the type only)."""
    writes.discard(task)
    if not task.cancelled() and task.exception() is not None:
        log.error("live session record write failed, session_id=%s error=%s", task.get_name(),
                  type(task.exception()).__name__)


async def finish_record_writes(writes: set, timeout_s: float) -> None:
    """At shutdown, before the pool and the database close: wait up to timeout_s for the pending record writes.
    A write still pending after that is logged with its session ID and cancelled (its record is lost)."""
    pending = set(writes)
    if not pending:
        return
    _, pending = await asyncio.wait(pending, timeout=timeout_s)
    for task in pending:
        log.error("live session record not stored before shutdown, session_id=%s", task.get_name())
        task.cancel()


async def refuse(websocket: WebSocket, code: str) -> None:
    """Refuse the handshake: a §6 denial response if the server supports one, else close before accept."""
    status, message = REFUSALS[code]
    log.info("live handshake refused, code=%s", code)
    if DENIAL_EXTENSION in websocket.scope.get("extensions", {}):
        await websocket.send_denial_response(JSONResponse(error_body(code, message), status_code=status))
    else:
        await websocket.close()


@dataclass(frozen=True)
class _End:
    """How a receiver or scorer task ended: an error to send, a normal stop (final sent), or the client gone."""
    error: LiveError | None = None
    stopped: bool = False


_GONE = _End()


async def _send_error_and_close(websocket: WebSocket, error: LiveError, session_id: str | None,
                                retry_after_s: int) -> None:
    """One §4.9 error, then close with its code; a client already gone is ignored."""
    retry = retry_after_s if error.code == "analysis_unavailable" else None
    try:
        await websocket.send_json(error_message(error.code, session_id, retry))
        await websocket.close(code=error.close_code)
    except (WebSocketDisconnect, OSError, RuntimeError):
        pass


class _LiveRun:
    """One accepted, admitted socket: start, the stream, the end, the record."""

    def __init__(self, websocket: WebSocket, account: ActiveSession, headers: Headers):
        app = websocket.app
        self.ws = websocket
        self.app = app
        self.config = app.state.config
        self.pool = app.state.pool
        self.account = account
        self.headers = headers
        self.limits = LiveLimits.from_config(self.config)
        self.core = LiveSession(self.limits)
        self.loop = asyncio.get_running_loop()
        self.idle_deadline = self.loop.time() + self.limits.idle_timeout_s
        self.queue: asyncio.Queue = asyncio.Queue()
        self.session_id: str | None = None
        self.started_at: str | None = None
        self.policy: LivePolicy | None = None
        self.aggregator: LiveAggregator | None = None
        self.ready_sent = False
        self.end_reason = DISCONNECTED  # until the stream says otherwise; also the reason when cancelled
        # What the client was sent (Q3: windows_total counts windows that got a window_update).
        self.sent_total = 0
        self.sent_kept = 0
        self.sent_running: dict | None = None
        self.latencies_s: list[float] = []

    # --- messages ---------------------------------------------------------------------------------

    async def _next_message(self) -> dict | None:
        """The next client message, or None if the client is gone. The idle deadline applies until stop."""
        if self.core.phase is Phase.DRAINING:
            message = await self.ws.receive()
        else:
            remaining = self.idle_deadline - self.loop.time()
            if remaining <= 0:
                raise LiveError("live_idle_timeout")
            try:
                message = await asyncio.wait_for(self.ws.receive(), remaining)
            except TimeoutError:
                raise LiveError("live_idle_timeout") from None
        if message["type"] == "websocket.disconnect":
            return None
        return message

    async def _send(self, message: dict) -> bool:
        """Send one message; False if the client is gone."""
        try:
            await self.ws.send_json(message)
        except (WebSocketDisconnect, OSError):
            return False
        return True

    # --- start ------------------------------------------------------------------------------------

    def _policy(self) -> LivePolicy:
        """The deployed bundle's policy, copied once; analysis_unavailable unless the analyzer is ready and not
        the mock (L1-R2)."""
        try:
            info = self.pool.info()
        except PoolUnavailable:
            raise LiveError("analysis_unavailable") from None
        if not info.ready or info.mock:
            raise LiveError("analysis_unavailable")
        values = {"threshold": info.threshold, "half_width": info.half_width,
                  "target_deferral": info.target_deferral, "deferral_on_fit": info.deferral_on_fit,
                  "n_spoof_fit": info.n_spoof_fit, "n_bonafide_fit": info.n_bonafide_fit,
                  "model_version": info.model_version, "profile_version": info.profile_version,
                  "policy_version": info.policy_version, "bundle_manifest_sha256": info.bundle_manifest_sha256}
        missing = sorted(name for name, value in values.items() if value is None)
        if missing:
            log.error("live start refused: the analyzer info has no %s", ", ".join(missing))
            raise LiveError(INTERNAL[0])
        return LivePolicy(**values)

    async def _start(self) -> bool:
        """Read the start, check the analyzer, send ready. False if the session ended before ready."""
        try:
            message = await self._next_message()
            if message is None:
                return False
            if message.get("bytes") is not None:
                self.core.on_binary(message["bytes"])  # before start: raises invalid_request
            text = message.get("text")
            if text is None:
                raise self.core.fail("invalid_request")
            self.core.on_text(text)  # only a valid start returns here; anything else raises
            self.policy = self._policy()
        except LiveError as exc:
            log.info("live start refused, code=%s", exc.code)
            await _send_error_and_close(self.ws, exc, None, self.config.analysis_retry_after_s)
            return False
        self.aggregator = LiveAggregator(self.policy)
        self.session_id = new_live_session_id()
        self.started_at = utc_now_iso()
        if not await self._send(ready_message(self.session_id, self.limits, is_mock=False)):
            return False
        self.ready_sent = True
        log.info("live session started, session_id=%s account_id=%s sample_rate=%s",
                 self.session_id, self.account.account_id, self.core.sample_rate)
        return True

    # --- stream -----------------------------------------------------------------------------------

    async def _receive_loop(self) -> _End:
        """Client messages into the core; complete windows into the queue with their arrival time."""
        while True:
            try:
                message = await self._next_message()
                if message is None:
                    return _GONE
                arrived = self.loop.time()
                data = message.get("bytes")
                if data is not None:
                    windows = self.core.on_binary(data)
                    if data:
                        self.idle_deadline = arrived + self.limits.idle_timeout_s
                    for window in windows:
                        self.queue.put_nowait((window, arrived))
                elif message.get("text") is not None:
                    self.core.on_text(message["text"])  # in a stream, only a first stop returns
                    self.queue.put_nowait(_STOP)
                else:
                    raise self.core.fail("invalid_request")
            except LiveError as exc:
                self.core.fail(exc.code)
                return _End(error=exc)

    async def _check_session(self) -> None:
        """The D47 session, checked per window and counted as activity (§4.8)."""
        try:
            active = await current_session(self.app.state.accounts, self.headers, self.config.session_idle_minutes)
        except STORE_ERRORS as exc:
            log.error("live session check failed, session_id=%s error=%s", self.session_id, type(exc).__name__)
            raise LiveError(INTERNAL[0]) from None
        if active is None:
            raise LiveError("session_expired")

    async def _score(self, window: LiveWindow) -> float | None:
        """The window's calibrated p (None if D17 dropped it), from a pool worker; each failure as its §4.9 code."""
        timeout_s = self.config.analysis_timeout_s
        try:
            async with self.pool.slot(wait_s=timeout_s) as job:
                self.core.window_started()  # it holds a worker: no longer waiting (Q5)
                return await self.pool.run_window(job, window.pcm, self.core.sample_rate, timeout_s)
        except (PoolBusy, PoolUnavailable, AnalyzerUnavailable):
            raise LiveError("analysis_unavailable") from None
        except TimeoutError:  # the pool already killed the worker and is replacing it
            raise LiveError("analysis_timeout") from None
        except AnalyzerFailed as exc:
            log.error("analyzer failed, session_id=%s\n%s", self.session_id, exc.worker_traceback)
            raise LiveError(INTERNAL[0]) from None
        except WorkerLost:
            log.error("analysis worker lost during a live window, session_id=%s", self.session_id)
            raise LiveError(INTERNAL[0]) from None

    async def _score_loop(self) -> _End:
        """Windows one at a time, in order; final after stop once every queued window is answered."""
        try:
            while True:
                item = await self.queue.get()
                if item is _STOP:
                    if not await self._send(self.aggregator.final(self.session_id)):
                        return _GONE
                    return _End(stopped=True)
                window, arrived = item
                await self._check_session()
                p = await self._score(window)
                update, trend = self.aggregator.add(window, p)
                if not await self._send(update):
                    return _GONE
                # No await between the send and these: the record counts exactly the updates sent.
                self.latencies_s.append(self.loop.time() - arrived)
                self.sent_total += 1
                self.sent_kept += p is not None
                self.sent_running = update["running_result"]
                if not await self._send(trend):
                    return _GONE
        except LiveError as exc:
            return _End(error=exc)
        except Exception as exc:  # never a value in the log: the type only
            log.error("live window failed, session_id=%s error=%s", self.session_id, type(exc).__name__)
            return _End(error=LiveError(INTERNAL[0]))

    async def _stream(self) -> str:
        """Run the receiver and the scorer until one ends the session; return the end reason."""
        receiver = asyncio.create_task(self._receive_loop())
        scorer = asyncio.create_task(self._score_loop())
        try:
            done, _ = await asyncio.wait({receiver, scorer}, return_when=asyncio.FIRST_COMPLETED)
            end = scorer.result() if scorer in done else receiver.result()
        finally:
            receiver.cancel()
            scorer.cancel()  # a window in flight: the pool kills and replaces its worker; waiting ones are dropped
        await asyncio.gather(receiver, scorer, return_exceptions=True)
        if end.stopped:
            try:
                await self.ws.close(code=CLOSE_NORMAL)
            except (WebSocketDisconnect, OSError, RuntimeError):
                pass
            return STOPPED
        if end.error is None:
            return DISCONNECTED
        self.core.fail(end.error.code)
        await _send_error_and_close(self.ws, end.error, self.session_id, self.config.analysis_retry_after_s)
        return END_REASONS[end.error.code]

    # --- end --------------------------------------------------------------------------------------

    def _record(self) -> LiveSessionRecord:
        p50, p95, max_ms = latency_summary_ms(self.latencies_s)
        running = self.sent_running or {}
        return LiveSessionRecord(
            session_id=self.session_id, account_id=self.account.account_id, started_at=self.started_at,
            ended_at=utc_now_iso(), end_reason=self.end_reason, sample_rate=self.core.sample_rate,
            windows_total=self.sent_total, windows_kept=self.sent_kept, prediction=running.get("prediction"),
            spoof_probability=running.get("spoof_probability"), confidence=running.get("confidence"),
            risk_level=running.get("risk_level"), model_version=self.policy.model_version,
            profile_version=self.policy.profile_version, policy_version=self.policy.policy_version,
            bundle_manifest_sha256=self.policy.bundle_manifest_sha256, latency_p50_ms=p50, latency_p95_ms=p95,
            latency_max_ms=max_ms, is_mock=False)

    async def _write(self, record: LiveSessionRecord) -> None:
        try:
            await run_in_threadpool(self.app.state.live_repository.add, record)
        except Exception:
            log.exception("live session record not stored, session_id=%s", record.session_id)

    async def _finish(self) -> None:
        """The end event and the one record; the write runs in its own task, so a cancelled handler (client
        gone, server shutdown) still completes it."""
        p50, p95, max_ms = latency_summary_ms(self.latencies_s)
        log.info("live session ended, session_id=%s account_id=%s sample_rate=%s windows_total=%s windows_kept=%s "
                 "end_reason=%s latency_p50_ms=%s latency_p95_ms=%s latency_max_ms=%s",
                 self.session_id, self.account.account_id, self.core.sample_rate, self.sent_total, self.sent_kept,
                 self.end_reason, p50, p95, max_ms)
        writes: set = self.app.state.live_writes
        task = asyncio.get_running_loop().create_task(self._write(self._record()), name=self.session_id)
        writes.add(task)
        task.add_done_callback(functools.partial(_record_write_done, writes))
        await asyncio.shield(task)

    async def run(self) -> None:
        try:
            if not await self._start():
                return
            self.end_reason = await self._stream()
        finally:
            if self.ready_sent:
                await self._finish()


@router.websocket("/live")
async def live(websocket: WebSocket) -> None:
    app = websocket.app
    config = app.state.config
    headers = Headers(scope=websocket.scope)
    if headers.get("origin") not in frozenset(config.allowed_origins):
        await refuse(websocket, "origin_not_allowed")
        return
    try:
        session = await current_session(app.state.accounts, headers, config.session_idle_minutes)
    except STORE_ERRORS as exc:
        log.error("live session check failed, error=%s", type(exc).__name__)
        await refuse(websocket, INTERNAL[0])
        return
    if session is None:
        await refuse(websocket, "session_expired")
        return
    websocket.scope.setdefault("state", {})[STATE_KEY] = session
    await websocket.accept()
    admission: LiveAdmission = app.state.live_admission
    if not admission.try_enter():
        log.info("live start refused, code=analysis_unavailable (%d live sessions open)", admission.open)
        await _send_error_and_close(websocket, LiveError("analysis_unavailable"), None, config.analysis_retry_after_s)
        return
    try:
        await _LiveRun(websocket, session, headers).run()
    finally:
        admission.leave()
