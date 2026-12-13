"""P4 part 2: live sessions V1-V6 over WebSocket /api/live (brief "Part 2"; docs/api_design.md §4.9).

Every run reuses part 1's checks, header, stop flag and summary (runs.Run): one sign-in, preflight on
/api/status (ready, not mock, F4 or F5), the host config and the tool commit. The session cookie and the Origin of
the base URL go in the WebSocket handshake (§4.9 "Handshake"). One session is then:

    start {"sample_rate": 48000, "format": "pcm_s16le"} -> ready -> audio messages -> stop -> final -> close 1000

Audio: part 1's signal (audio.mono_samples: 27 tones at about -20 dBFS, seed 2026) at 48 kHz mono, so D17's energy
filter keeps every window, as for uploads. One 60 s block is made once and looped for longer sessions. Messages
hold 4,800 samples (100 ms, 9,600 B) and are sent at real-time pace: message k leaves at start + k x 0.1 s.

Window latency (brief): from the moment the message holding a window's last sample was handed to the socket to the
moment its window_update arrived, on the client clock. A 2 s window is exactly 20 messages, so window i ends with
message 20 x (i + 1) - 1. The server's own p50/p95/max per session are exported on the host (host.py export-live).

The limits the server uses (message cap, idle limit, session limit) are read from ready, never typed in. If they
differ from the host config, the run stops: results from two setups are never mixed (run sheet, stop rules).

Stop rules, on top of part 1's (preflight; 20 consecutive 5xx for V2's mixed uploads; Ctrl+C):
- a window_update labelled no_speech (the audio must keep every window, as runs.py requires for uploads);
- a refused handshake, or a session that ends without a close frame or with 1011 or 1012: the API failed or
  restarted, which is what the host sampler's 3.3 GiB safety stop does (host.py). More sessions would measure
  a restart, not the service;
- in V2's alone phase, a session refused at admission (analysis_unavailable, close 1013): every level is at most
  L (checked before the first session), so a refusal there means a slot was not free when it should be, not a
  measurement. In the mixed phase a 1013 is a result (the L rule counts it).
Expected refusals (V3's 1013, V4's 1009, V5's and V6's 4408) are measurements, not stops.

Records after the header: "live_setup" (once), "session" (one per session), "window" (one per window_update:
index, label and latency; never p or a result), and part 1's "request" records for V2's mixed uploads.
"""
from __future__ import annotations

import asyncio
import hashlib
import json
import sys
import threading
import time

from websockets.asyncio.client import connect
from websockets.exceptions import ConnectionClosed, InvalidStatus, WebSocketException

from tools.loadtest import audio
from tools.loadtest.client import COOKIE_NAME
from tools.loadtest.results import latency_summary, utc_now
from tools.loadtest.runs import Run, load_host_config

RATE = 48_000
MESSAGE_SAMPLES = 4_800  # 100 ms, 9,600 B (brief "Part 2")
MESSAGE_S = MESSAGE_SAMPLES / RATE
WINDOW_S = 2  # §4.9 ready.window_s, checked against ready
WINDOW_MESSAGES = WINDOW_S * RATE // MESSAGE_SAMPLES  # 20
SOURCE_SECONDS = 60  # one block, looped
PACE = 1.0  # wall seconds per stream second: 1.0 is real time (tests lower it)
CONNECT_TIMEOUT_S = 10.0
REPLY_TIMEOUT_S = 30.0  # longest wait for ready, or for final after stop
IDLE_GRACE_S = 15.0  # V6: how long past idle_timeout_s to wait for the server's error
LIVE_CONFIG_KEYS = ("live_sessions_max", "live_max_message_bytes", "live_window_backlog", "live_idle_timeout_s",
                    "live_max_session_s", "live_sample_rate_min", "live_sample_rate_max")
READY_VS_CONFIG = (("max_message_bytes", "live_max_message_bytes"), ("idle_timeout_s", "live_idle_timeout_s"),
                   ("max_session_s", "live_max_session_s"))
SERVER_FAILURE_CLOSES = {None, 1006, 1011, 1012}  # no close frame, abnormal, internal error, service restart


def ws_url(base_url: str) -> str:
    """https://host -> wss://host/api/live; http://localhost -> ws:// (development only, as client.origin_of)."""
    scheme, rest = base_url.split("://", 1)
    return {"https": "wss", "http": "ws"}[scheme] + "://" + rest + "/api/live"


def source_pcm(seed: int) -> bytes:
    """SOURCE_SECONDS of part 1's signal at 48 kHz, mono s16le."""
    return audio.mono_samples(RATE, SOURCE_SECONDS * RATE, seed).astype("<i2").tobytes()


def messages(pcm: bytes, seconds: float):
    """The audio messages for `seconds` of stream time, looping the source block."""
    size = MESSAGE_SAMPLES * 2
    for k in range(int(round(seconds / MESSAGE_S))):
        start = (k * size) % len(pcm)
        yield pcm[start:start + size]


def live_config(host_config_path) -> dict:
    """The live_* values of the host config; stops before any sign-in if the stack had no L1 when it was written."""
    config = load_host_config(host_config_path)["config"]
    missing = [k for k in LIVE_CONFIG_KEYS if config.get(k) is None]
    if missing:
        raise SystemExit(f"{host_config_path}: no {missing}; write it with `host.py config` on a stack with L1")
    return {k: config[k] for k in LIVE_CONFIG_KEYS}


class LiveRun:
    """One V measurement: part 1's Run, the live setup record, session and window records, the live stop rules."""

    def __init__(self, args, measurement: str):
        self.live = live_config(args.host_config)
        self.run = Run(args, measurement)
        self.measurement = measurement
        self.url = getattr(args, "ws_url", None) or ws_url(self.run.session.base_url)  # tests: a fake server
        self.pcm = source_pcm(args.seed)
        self.sessions: list[dict] = []
        self.windows: list[dict] = []
        self._lock = threading.Lock()
        self.run.out.write({"type": "live_setup", "run_id": self.run.run_id, "url_path": "/api/live",
                            "sample_rate": RATE, "message_samples": MESSAGE_SAMPLES, "pace": PACE,
                            "live_config": self.live,
                            "source": {"seconds": SOURCE_SECONDS, "seed": args.seed, "looped": True,
                                       "sha256": hashlib.sha256(self.pcm).hexdigest()}})

    @property
    def stop(self) -> threading.Event:
        return self.run.stop

    def halt(self, reason: str) -> None:
        self.run._halt(reason)

    def note_window(self, record: dict) -> None:
        record["run_id"] = self.run.run_id
        self.run.out.write(record)
        with self._lock:
            self.windows.append(record)
        if record["label"] == "no_speech":
            self.halt(f"window {record['index']} of {record['session_id']} was labelled no_speech (the audio must "
                      "keep every window)")

    def note_session(self, record: dict) -> None:
        record["run_id"] = self.run.run_id
        self.run.out.write(record)
        with self._lock:
            self.sessions.append(record)
        if record["handshake_status"] is not None:
            self.halt(f"the handshake was refused with HTTP {record['handshake_status']}")
        elif record["close_code"] in SERVER_FAILURE_CLOSES and not record["stopped_by_tool"]:
            self.halt(f"a session ended with close {record['close_code']} ({record['error_code']}): the API "
                      "failed or restarted")
        elif (record["measurement"] == "V2" and record["run_label"] == "alone"
              and record["error_code"] == "analysis_unavailable"):
            self.halt(f"V2 alone level {record['level']} (at most L) was refused at admission "
                      f"(analysis_unavailable, close {record['close_code']}): a slot was not free")
        ready = record["ready"]
        if ready:
            for server_key, config_key in READY_VS_CONFIG:
                if ready.get(server_key) != self.live[config_key]:
                    self.halt(f"ready.{server_key} = {ready.get(server_key)} but the host config says "
                              f"{self.live[config_key]}: the config changed or the host config is stale")
            if ready.get("is_mock") is not False:
                self.halt("ready.is_mock is not false")

    def drive(self, coro) -> None:
        """Run sessions; Ctrl+C stops the run cleanly (senders send stop; the summary is still written)."""
        try:
            asyncio.run(coro)
        except KeyboardInterrupt:
            self.halt("stopped by the operator (Ctrl+C)")

    def pause(self, seconds: float) -> None:
        try:
            self.stop.wait(seconds)
        except KeyboardInterrupt:
            self.halt("stopped by the operator (Ctrl+C)")

    def finish(self, extra: dict | None = None) -> int:
        with self._lock:
            records = self.sessions + self.windows
        return self.run.finish({"live": summarize(records), **(extra or {})})


def _close_code(exc: ConnectionClosed) -> int | None:
    return exc.rcvd.code if exc.rcvd else None


async def session(lr: LiveRun, *, seconds: float | None, run_label: str, level: int, index: int,
                  mode: str = "normal", started: asyncio.Event | None = None) -> dict:
    """One live session; returns and records its session record.

    mode: normal (stream `seconds`, then stop), cap (V4: a message of exactly the cap, then one byte more),
    long (V5: stream past ready.max_session_s), idle (V6: `seconds` of audio, then silence)."""
    record = {"type": "session", "measurement": lr.measurement, "run_label": run_label, "level": level,
              "index": index, "mode": mode, "started_utc": utc_now(), "handshake_status": None, "session_id": None,
              "ready": None, "error_code": None, "retry_after_s": None, "close_code": None, "error_after_s": None,
              "stream_s_sent": 0.0, "windows_received": 0, "no_speech_windows": 0, "trend_messages": 0,
              "final": None, "stopped_by_tool": False}
    latencies: list[float] = []
    sent_at: dict[int, float] = {}  # message number -> when it was handed to the socket
    marks = {"audio_end": None, "error": None}
    headers = {"Cookie": f"{COOKIE_NAME}={lr.run.session.cookie}"}  # never written to a record
    try:
        async with connect(lr.url, origin=lr.run.session.origin, additional_headers=headers,
                           open_timeout=CONNECT_TIMEOUT_S, close_timeout=5, max_size=2 ** 20) as ws:
            try:
                await ws.send(json.dumps({"type": "start", "sample_rate": RATE, "format": "pcm_s16le"}))
            except ConnectionClosed:
                pass  # V3's extra session: L1 sends its error right after accept and closes (§4.9); read it below
            try:
                first = json.loads(await asyncio.wait_for(ws.recv(), REPLY_TIMEOUT_S))
            except ConnectionClosed as exc:
                record["close_code"] = _close_code(exc)
                return _done(lr, record, latencies)
            if first.get("type") == "error":  # V3's extra session: refused at admission
                record |= {"error_code": first["error"]["code"], "retry_after_s": first.get("retry_after_s")}
                try:
                    await asyncio.wait_for(ws.recv(), REPLY_TIMEOUT_S)
                except ConnectionClosed as exc:
                    record["close_code"] = _close_code(exc)
                return _done(lr, record, latencies)
            if first.get("type") != "ready" or first.get("window_s") != WINDOW_S:
                raise RuntimeError(f"expected ready with window_s {WINDOW_S}, got {first}")
            record |= {"session_id": first["session_id"], "ready": {k: first.get(k) for k in (
                "window_s", "warmup_kept_windows", "max_message_bytes", "idle_timeout_s", "max_session_s",
                "is_mock")}}
            if started is not None:
                started.set()

            async def receive():
                while True:
                    message = json.loads(await ws.recv())
                    now = time.perf_counter()
                    kind = message.get("type")
                    if kind == "window_update":
                        i = message["window"]["index"]
                        last = WINDOW_MESSAGES * (i + 1) - 1
                        latency = now - sent_at[last] if last in sent_at else None
                        if latency is not None:
                            latencies.append(latency)
                        record["windows_received"] += 1
                        record["no_speech_windows"] += message["window"]["label"] == "no_speech"
                        lr.note_window({"type": "window", "measurement": lr.measurement, "run_label": run_label,
                                        "level": level, "session_id": record["session_id"], "index": i,
                                        "label": message["window"]["label"], "latency_s": latency,
                                        "received_utc": utc_now()})
                    elif kind == "trend":
                        record["trend_messages"] += 1
                    elif kind == "final":
                        record["final"] = {k: message.get(k) for k in ("windows_total", "windows_kept")}
                    elif kind == "error":
                        marks["error"] = now
                        record.update(error_code=message["error"]["code"],
                                      retry_after_s=message.get("retry_after_s"))

            async def send():
                t0 = time.perf_counter()
                if mode == "cap":
                    cap = record["ready"]["max_message_bytes"]
                    await ws.send(lr.pcm[:cap])  # exactly the cap: accepted
                    record["stream_s_sent"] = cap / 2 / RATE
                    await asyncio.sleep(0.5 * PACE)
                    await ws.send(lr.pcm[:cap + 1])  # one byte more: message_too_large, 1009
                    return
                duration = record["ready"]["max_session_s"] + 2 if mode == "long" else seconds
                for k, chunk in enumerate(messages(lr.pcm, duration)):
                    if lr.stop.is_set():
                        record["stopped_by_tool"] = True
                        break
                    delay = t0 + k * MESSAGE_S * PACE - time.perf_counter()
                    if delay > 0:
                        await asyncio.sleep(delay)
                    await ws.send(chunk)
                    sent_at[k] = time.perf_counter()
                    record["stream_s_sent"] = (k + 1) * MESSAGE_S
                marks["audio_end"] = time.perf_counter()
                if mode != "idle":  # idle: say nothing; the server's idle limit must end the session
                    await ws.send(json.dumps({"type": "stop"}))

            receiver = asyncio.create_task(receive())
            try:
                await send()
            except ConnectionClosed:
                pass  # the server ended the session while we sent (V4, V5, a failure): the receiver records it
            limit = record["ready"]["idle_timeout_s"] + IDLE_GRACE_S if mode == "idle" else REPLY_TIMEOUT_S
            try:
                await asyncio.wait_for(receiver, limit)
            except ConnectionClosed as exc:
                record["close_code"] = _close_code(exc)
            except asyncio.TimeoutError:
                record |= {"error_code": record["error_code"] or "no_answer_in_time", "stopped_by_tool": True}
            if marks["error"] is not None and marks["audio_end"] is not None:
                record["error_after_s"] = marks["error"] - marks["audio_end"]
    except InvalidStatus as exc:
        record["handshake_status"] = exc.response.status_code
    except ConnectionClosed as exc:
        record["close_code"] = _close_code(exc)
    except (OSError, asyncio.TimeoutError, WebSocketException) as exc:
        record["error_code"] = record["error_code"] or type(exc).__name__
    return _done(lr, record, latencies)


def _done(lr: LiveRun, record: dict, latencies: list[float]) -> dict:
    record |= {"ended_utc": utc_now(), "window_latency_s": latency_summary(latencies)}
    lr.note_session(record)
    return record


def _key(r: dict) -> str:
    return f"{r['measurement']}/{r['run_label']}@{r['level']}"


def summarize(records: list[dict]) -> dict:
    """Per measurement, run label and level: sessions, close/error codes, retry_after_s, window latency (pooled
    over the window records), windows received and no_speech windows. No network; also used by `summarize`."""
    groups: dict[str, dict] = {}
    for r in records:
        if r.get("type") != "session":
            continue
        g = groups.setdefault(_key(r), {"sessions": 0, "by_close": {}, "latencies": [], "windows_received": 0,
                                        "no_speech_windows": 0, "retry_after_s": set()})
        g["sessions"] += 1
        close = f"{r['close_code']}" + (f"/{r['error_code']}" if r.get("error_code") else "")
        g["by_close"][close] = g["by_close"].get(close, 0) + 1
        g["windows_received"] += r["windows_received"]
        g["no_speech_windows"] += r["no_speech_windows"]
        if r.get("retry_after_s") is not None:
            g["retry_after_s"].add(r["retry_after_s"])
    for r in records:
        if r.get("type") == "window" and r.get("latency_s") is not None and _key(r) in groups:
            groups[_key(r)]["latencies"].append(r["latency_s"])
    return {"groups": {key: {"sessions": g["sessions"], "by_close": g["by_close"],
                             "window_latency_s": latency_summary(g["latencies"]),
                             "windows_received": g["windows_received"], "no_speech_windows": g["no_speech_windows"],
                             "retry_after_s": sorted(g["retry_after_s"])}
                       for key, g in sorted(groups.items())}}


def _last(lr: LiveRun) -> dict:
    return lr.sessions[-1] if lr.sessions else {}


def v1(args) -> int:
    """V1: one session of `--seconds` (60) at real-time pace."""
    lr = LiveRun(args, "V1")
    lr.drive(session(lr, seconds=args.seconds, run_label="one", level=1, index=0))
    return lr.finish()


def _uploads(lr: LiveRun, deadline: float, sessions: int) -> None:
    """One thread of V2's mixed load: maximum WAVs back to back until the deadline (part 1's U2 loop)."""
    run = lr.run
    with run.session.client() as http:
        while not run.stop.is_set() and time.monotonic() < deadline:
            record = run.session.upload(http, run.files["max_wav"])
            record |= {"level": run.k, "level_seconds": None, "live_sessions": sessions, "phase": "mixed"}
            run.note(record)
            if record["status"] == 503 and record.get("retry_after"):
                run.stop.wait(min(float(record["retry_after"]), max(0.0, deadline - time.monotonic())))


def v2(args) -> int:
    """V2: `--levels` (1 2 3) concurrent sessions for `--level-seconds` (120) each, alone; then each level again
    with K threads of maximum-size uploads (the D53 (3) mix). Needs live_sessions_max >= the largest level."""
    lr = LiveRun(args, "V2")
    if max(args.levels) > lr.live["live_sessions_max"]:
        lr.halt(f"level {max(args.levels)} needs live_sessions_max >= {max(args.levels)}; the host config has "
                f"{lr.live['live_sessions_max']} (V2 runs in setup B)")
        return lr.finish()
    done = []
    steps = [(phase, level) for phase in args.phases for level in args.levels]
    for n, (phase, level) in enumerate(steps):
        if lr.stop.is_set():
            break
        start = utc_now()
        threads = []
        if phase == "mixed":
            deadline = time.monotonic() + args.level_seconds * PACE
            threads = [threading.Thread(target=_uploads, args=(lr, deadline, level)) for _ in range(lr.run.k)]
            for t in threads:
                t.start()

        async def level_sessions(level=level, phase=phase):
            await asyncio.gather(*(session(lr, seconds=args.level_seconds, run_label=phase, level=level, index=i)
                                   for i in range(level)))
        lr.drive(level_sessions())
        for t in threads:
            while t.is_alive():
                try:
                    t.join(0.5)
                except KeyboardInterrupt:
                    lr.halt("stopped by the operator (Ctrl+C)")
        done.append({"phase": phase, "level": level, "started_utc": start, "ended_utc": utc_now()})
        print(f"V2 {phase} level {level} done", file=sys.stderr)
        if n != len(steps) - 1:
            lr.pause(args.pause_seconds * PACE)
    return lr.finish({"levels": done})


def v3(args) -> int:
    """V3: L sessions streaming (L = live_sessions_max), then one more: it must get analysis_unavailable with
    retry_after_s and close 1013."""
    lr = LiveRun(args, "V3")
    n = lr.live["live_sessions_max"]

    async def admission():
        events = [asyncio.Event() for _ in range(n)]
        held = [asyncio.create_task(session(lr, seconds=args.seconds, run_label="held", level=n, index=i,
                                            started=events[i])) for i in range(n)]
        try:
            await asyncio.wait_for(asyncio.gather(*(e.wait() for e in events)), REPLY_TIMEOUT_S)
        except asyncio.TimeoutError:
            lr.halt(f"the {n} held sessions did not all reach ready")
        if not lr.stop.is_set():
            await session(lr, seconds=args.seconds, run_label="extra", level=n, index=n)
        await asyncio.gather(*held)
    lr.drive(admission())
    extra = [s for s in lr.sessions if s["run_label"] == "extra"]
    refused = bool(extra) and extra[0]["error_code"] == "analysis_unavailable" and extra[0]["close_code"] == 1013
    return lr.finish({"l": n, "extra_session_refused_1013": refused})


def v4(args) -> int:
    """V4: one message of exactly the cap (accepted), then one byte more: message_too_large, close 1009."""
    lr = LiveRun(args, "V4")
    lr.drive(session(lr, seconds=None, run_label="cap", level=1, index=0, mode="cap"))
    s = _last(lr)
    return lr.finish({"cap_refused_1009": s.get("error_code") == "message_too_large" and s.get("close_code") == 1009})


def v5(args) -> int:
    """V5: one session past ready.max_session_s of stream time: live_too_long, close 4408. Run `host.py sample`
    alongside for memory at the start and the end."""
    lr = LiveRun(args, "V5")
    lr.drive(session(lr, seconds=None, run_label="long", level=1, index=0, mode="long"))
    s = _last(lr)
    latencies = [w["latency_s"] for w in lr.windows if w["latency_s"] is not None]
    per_minute = 60 // WINDOW_S
    return lr.finish({"too_long_4408": s.get("error_code") == "live_too_long" and s.get("close_code") == 4408,
                      "first_minute_latency_s": latency_summary(latencies[:per_minute]),
                      "last_minute_latency_s": latency_summary(latencies[-per_minute:])})


def v6(args) -> int:
    """V6: `--audio-seconds` (4) of audio, then silence: live_idle_timeout, close 4408, about idle_timeout_s
    after the last audio."""
    lr = LiveRun(args, "V6")
    lr.drive(session(lr, seconds=args.audio_seconds, run_label="idle", level=1, index=0, mode="idle"))
    s = _last(lr)
    return lr.finish({"idle_4408": s.get("error_code") == "live_idle_timeout" and s.get("close_code") == 4408,
                      "error_after_last_audio_s": s.get("error_after_s")})


COMMANDS = {"v1": v1, "v2": v2, "v3": v3, "v4": v4, "v5": v5, "v6": v6}
