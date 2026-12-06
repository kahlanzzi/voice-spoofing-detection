"""WebSocket /api/live sessions end to end (api/routers/live.py; docs/api_design.md §4.9; D51, D52, D53).

Apps here run LiveFakeAnalyzer (tests/api/_analyzers.py) in a real spawned pool worker: a non-mock analyzer with
a bundle hash and policy values, whose window_p is scripted by each window's first int16 sample. Audio is 8 kHz,
so one 2 s window is 16,000 samples (32,000 bytes, one binary message). Short timers: live_idle_timeout_s,
analysis_timeout_s and analysis_retry_after_s are 1 s; live_max_session_s keeps its config value (600) except in
the live_too_long test. Tests whose client does several steps before stop give themselves a longer idle timer.

Records are written after the socket closes, or in a task that survives the handler's cancellation (a client
leaving the TestClient context cancels the app at once), so tests wait for them (record_of). Every test ends
with no live session open (the live_app teardown), and every session that reached ready has exactly one record.
"""
from __future__ import annotations

import dataclasses
import functools
import logging
import struct
import threading
import time
from typing import Callable

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from api.db import StoreError
from api.live_protocol import LIVE_ERRORS, LivePolicy
from api.main import create_app
from api.repository import LIVE_SESSION_COLUMNS, LiveSessionRecord
from api.routers.live import LiveAdmission, latency_summary_ms
from src.risk.aggregate import file_decision, label_windows
from tests.api._analyzers import LIVE_MODEL_VERSION, LIVE_POLICY, LIVE_SHA, LiveFakeAnalyzer, builds, started
from tests.api._pg import config_query
from tests.api.conftest import ANALYST, HTTPS, signed_in
from tools.loadtest.results import percentile

LIVE = "wss://testserver/api/live"
RATE = 8000
WINDOW_SAMPLES = 2 * RATE
START = {"type": "start", "sample_rate": RATE, "format": "pcm_s16le"}
STOP = {"type": "stop"}
WAIT_S = 15

# First samples of LiveFakeAnalyzer (LIVE_COMMANDS).
HANG, EXIT, ERROR, UNAVAILABLE, DROPPED, WAIT = -1, -2, -3, -4, -5, -6


def window(first: int) -> bytes:
    """One 2 s window at RATE whose first sample is first (the fake's script), the rest silence."""
    return struct.pack("<h", first) + bytes(2 * (WINDOW_SAMPLES - 1))


def wait_until(predicate: Callable[[], bool], timeout_s: float = WAIT_S) -> None:
    deadline = time.monotonic() + timeout_s
    while not predicate():
        if time.monotonic() > deadline:
            raise AssertionError("condition not met in time")
        time.sleep(0.02)


def rows(cfg) -> list[LiveSessionRecord]:
    return [LiveSessionRecord(*row) for row in
            config_query(cfg, f"SELECT {', '.join(LIVE_SESSION_COLUMNS)} FROM live_session ORDER BY session_id")]


def record_of(cfg, session_id: str) -> LiveSessionRecord:
    """The session's one record, once written."""
    wait_until(lambda: any(r.session_id == session_id for r in rows(cfg)))
    found = [r for r in rows(cfg) if r.session_id == session_id]
    assert len(found) == 1
    return found[0]


def until_close(websocket) -> tuple[list[dict], int]:
    """Every message the server sends until it closes, and the close code."""
    messages = []
    with pytest.raises(WebSocketDisconnect) as info:
        while True:
            messages.append(websocket.receive_json())
    return messages, info.value.code


def paced(websocket, firsts) -> list[dict]:
    """Send windows as a client at real pace would, relative to scoring: each after the previous one's
    window_update and trend (a burst would pass live_window_backlog)."""
    messages = []
    for first in firsts:
        websocket.send_bytes(window(first))
        messages += [websocket.receive_json(), websocket.receive_json()]
    return messages


def started_session(websocket) -> str:
    websocket.send_json(START)
    ready = websocket.receive_json()
    assert ready["type"] == "ready"
    return ready["session_id"]


def error_of(code: str, session_id, retry_after_s=None) -> dict:
    message = {"type": "error", "error": {"code": code, "message": LIVE_ERRORS[code][1], "request_id": None},
               "session_id": session_id}
    if retry_after_s is not None:
        message["retry_after_s"] = retry_after_s
    return message


def no_leak(client) -> None:
    wait_until(lambda: client.app.state.live_admission.open == 0)


def pool_idle(client) -> None:
    wait_until(lambda: client.app.state.pool.counts() == {"idle": 1, "held": 0, "restarting": 0}, 30)


@pytest.fixture
def control(tmp_path):
    folder = tmp_path / "control"
    folder.mkdir()
    return folder


@pytest.fixture
def live_app(config, control):
    """make(**config changes) -> (signed-in client, config) of an app whose pool runs LiveFakeAnalyzer."""
    clients = []

    def make(**changes):
        cfg = dataclasses.replace(config, **{"live_idle_timeout_s": 1, "analysis_timeout_s": 1,
                                             "analysis_retry_after_s": 1, **changes})
        client = TestClient(create_app(cfg, analyzer_factory=functools.partial(LiveFakeAnalyzer, str(control))),
                            base_url=HTTPS)
        client.__enter__()
        clients.append(client)
        signed_in(client)
        return client, cfg

    yield make
    (control / "release").touch()  # frees a worker still waiting
    try:
        for client in clients:
            no_leak(client)  # every end path releases its admission slot
    finally:
        for client in clients:
            client.__exit__(None, None, None)


def account_id(client) -> int:
    return client.app.state.accounts.get_account(ANALYST).account_id


def expected_policy(update: dict) -> LivePolicy:
    provenance = update["policy_provenance"]
    return LivePolicy(**{name: provenance[name] for name in ("threshold", "half_width", "target_deferral",
                                                             "deferral_on_fit", "n_spoof_fit", "n_bonafide_fit")},
                      model_version=update["model_version"], profile_version=update["profile_version"],
                      policy_version=update["policy_version"], bundle_manifest_sha256=update["bundle_manifest_sha256"])


def check_latencies(record: LiveSessionRecord) -> None:
    values = (record.latency_p50_ms, record.latency_p95_ms, record.latency_max_ms)
    assert all(isinstance(v, int) and not isinstance(v, bool) and v >= 0 for v in values)
    assert record.latency_p50_ms <= record.latency_p95_ms <= record.latency_max_ms


# --- stop: every window answered, final, 1000 --------------------------------------------------------

def test_stop_answers_every_window_in_order_then_final_and_one_record(live_app, caplog):
    caplog.set_level(logging.INFO, logger="api")
    client, cfg = live_app()
    firsts = [100, 200, DROPPED, 900, 800]
    with client.websocket_connect(LIVE) as websocket:
        websocket.send_json(START)
        ready = websocket.receive_json()
        messages = paced(websocket, firsts)
        websocket.send_json(STOP)
        rest, code = until_close(websocket)
        messages += rest
    sid = ready["session_id"]
    assert ready == {"type": "ready", "session_id": sid, "window_s": 2, "warmup_kept_windows": 3,
                     "max_message_bytes": cfg.live_max_message_bytes, "idle_timeout_s": 1,
                     "max_session_s": cfg.live_max_session_s, "is_mock": False}
    assert code == 1000
    updates, trends, final = messages[0:-1:2], messages[1:-1:2], messages[-1]
    assert [m["type"] for m in messages] == ["window_update", "trend"] * 5 + ["final"]
    policy = expected_policy(updates[0])
    assert {name: updates[0]["policy_provenance"][name] for name in LIVE_POLICY} == LIVE_POLICY
    assert (updates[0]["model_version"], updates[0]["bundle_manifest_sha256"]) == (LIVE_MODEL_VERSION, LIVE_SHA)
    ps = [0.1, 0.2, None, 0.9, 0.8]
    for i, (update, trend, p) in enumerate(zip(updates, trends, ps)):
        assert update["window"] == {"index": i, "start_s": 2.0 * i, "end_s": 2.0 * (i + 1), "p": p,
                                    "label": label_windows([p], policy)[0]}
        assert trend == {"type": "trend", "window_index": i, "last5_mean_p": None}  # 4 kept: never 5
    assert [u["running_result"] is None for u in updates] == [True, True, True, False, False]
    kept = [p for p in ps if p is not None]
    decision = file_decision(kept, policy)
    running = {"spoof_probability": decision.spoof_probability, "prediction": decision.prediction,
               "confidence": decision.confidence, "risk_level": decision.risk_level}
    assert final == {"type": "final", "session_id": sid, "windows_total": 5, "windows_kept": 4,
                     "running_result": running}

    record = record_of(cfg, sid)
    assert (record.account_id, record.end_reason, record.sample_rate, record.windows_total, record.windows_kept) == \
        (account_id(client), "stopped", RATE, 5, 4)
    assert (record.prediction, record.spoof_probability, record.confidence, record.risk_level) == \
        (decision.prediction, decision.spoof_probability, decision.confidence, decision.risk_level)
    assert (record.model_version, record.bundle_manifest_sha256, record.is_mock) == (LIVE_MODEL_VERSION, LIVE_SHA,
                                                                                    False)
    assert record.started_at <= record.ended_at
    check_latencies(record)

    # Two service-log events, with no address, audio or window value.
    lines = [r.getMessage() for r in caplog.records if sid in r.getMessage()]
    assert len(lines) == 2
    assert lines[0] == f"live session started, session_id={sid} account_id={account_id(client)} sample_rate={RATE}"
    assert lines[1].startswith(f"live session ended, session_id={sid} account_id={account_id(client)} "
                               f"sample_rate={RATE} windows_total=5 windows_kept=4 end_reason=stopped latency_p50_ms=")
    text = "\n".join(r.getMessage() for r in caplog.records)
    for value in ("0.1", "0.2", "0.9", "0.8", "testclient", "authentic", "synthetic", "uncertain"):
        assert value not in text


def test_stop_with_fewer_than_3_kept_windows_has_no_result(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        paced(websocket, (100, DROPPED, 200))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert code == 1000
    assert messages[-1] == {"type": "final", "session_id": sid, "windows_total": 3, "windows_kept": 2,
                            "running_result": None}
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total, record.windows_kept) == ("stopped", 3, 2)
    assert (record.prediction, record.spoof_probability, record.confidence, record.risk_level) == (None,) * 4
    check_latencies(record)


def test_stop_without_a_window_has_no_latency(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(bytes(2 * (WINDOW_SAMPLES - 1)))  # less than one window: dropped at stop
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([{"type": "final", "session_id": sid, "windows_total": 0, "windows_kept": 0,
                                  "running_result": None}], 1000)
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total, record.latency_p50_ms, record.latency_max_ms) == \
        ("stopped", 0, None, None)


# --- the client leaves ------------------------------------------------------------------------------

def test_a_disconnect_cancels_the_window_in_flight_and_drops_the_waiting_ones(live_app, control):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(WAIT))
        wait_until(lambda: started(control))  # in flight on the worker
        websocket.send_bytes(window(100))
        websocket.send_bytes(window(100))
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total, record.windows_kept, record.latency_p50_ms) == \
        ("disconnected", 0, 0, None)
    wait_until(lambda: builds(control) == 2)  # the worker of the cancelled window was killed and replaced
    pool_idle(client)


# --- limits -----------------------------------------------------------------------------------------

def test_no_audio_after_ready_ends_with_live_idle_timeout(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("live_idle_timeout", sid)], 4408)
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total) == ("idle_timeout", 0)


def test_no_start_ends_with_live_idle_timeout_and_no_record(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("live_idle_timeout", None)], 4408)
    no_leak(client)
    assert rows(cfg) == []


def test_stream_time_past_the_limit_ends_with_live_too_long(live_app):
    client, cfg = live_app(live_max_session_s=4)
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(100))
        websocket.send_bytes(window(100))
        websocket.send_bytes(struct.pack("<h", 100))  # 4 s plus one sample
        messages, code = until_close(websocket)
    assert (messages[-1], code) == (error_of("live_too_long", sid), 4408)
    updates = [m for m in messages if m["type"] == "window_update"]
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total) == ("too_long", len(updates))


def test_more_waiting_windows_than_the_backlog_ends_with_live_overloaded(live_app):
    client, cfg = live_app(live_window_backlog=2)
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        for first in (WAIT, 100, 100, 100):
            websocket.send_bytes(window(first))
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("live_overloaded", sid)], 1013)
    assert record_of(cfg, sid).end_reason == "overloaded"


def test_a_message_above_the_size_limit_is_message_too_large(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(bytes(cfg.live_max_message_bytes + 2))
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("message_too_large", sid)], 1009)
    assert record_of(cfg, sid).end_reason == "error"


# --- the pool and the analyzer ------------------------------------------------------------------------

def test_a_window_past_analysis_timeout_s_ends_with_analysis_timeout(live_app, control):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(HANG))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("analysis_timeout", sid)], 1013)
    assert record_of(cfg, sid).end_reason == "timeout"
    wait_until(lambda: builds(control) == 2)
    pool_idle(client)


def test_no_free_worker_within_analysis_timeout_s_is_analysis_unavailable(live_app, control):
    client, cfg = live_app(live_sessions_max=2)
    with client.websocket_connect(LIVE) as first:
        first_sid = started_session(first)
        first.send_bytes(window(WAIT))  # holds the only worker
        first.send_json(STOP)
        wait_until(lambda: started(control))
        with client.websocket_connect(LIVE) as second:
            sid = started_session(second)
            second.send_bytes(window(100))
            second.send_json(STOP)
            messages, code = until_close(second)
        until_close(first)
    assert (messages, code) == ([error_of("analysis_unavailable", sid, retry_after_s=1)], 1013)
    assert record_of(cfg, sid).end_reason == "unavailable"
    record_of(cfg, first_sid)


def test_an_unavailable_analyzer_is_analysis_unavailable(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(UNAVAILABLE))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("analysis_unavailable", sid, retry_after_s=1)], 1013)
    assert record_of(cfg, sid).end_reason == "unavailable"


@pytest.mark.parametrize("first", [ERROR, EXIT], ids=["analyzer-error", "worker-lost"])
def test_an_analyzer_failure_is_internal_error(live_app, first):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(first))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("internal_error", sid)], 1011)
    assert record_of(cfg, sid).end_reason == "error"
    pool_idle(client)


# --- the D47 session ----------------------------------------------------------------------------------

def test_a_session_ended_during_the_stream_is_session_expired(live_app):
    client, cfg = live_app(live_idle_timeout_s=30)
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        assert client.app.state.accounts.set_disabled(ANALYST, True) == 1  # ends its sessions
        websocket.send_bytes(window(100))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("session_expired", sid)], 4401)
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total) == ("session_expired", 0)


# --- protocol faults after ready -------------------------------------------------------------------------

def test_an_odd_byte_count_after_ready_is_invalid_request(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(b"\x00\x00\x00")
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("invalid_request", sid)], 4400)
    assert record_of(cfg, sid).end_reason == "error"


def test_a_second_stop_is_invalid_request(live_app):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(WAIT))
        websocket.send_json(STOP)
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("invalid_request", sid)], 4400)
    assert record_of(cfg, sid).end_reason == "error"


# --- refusals before ready: an error with session_id null, and no record ---------------------------------

@pytest.mark.parametrize("send, code, close", [
    (lambda ws: ws.send_json({**START, "sample_rate": 7999}), "unsupported_audio", 4400),
    (lambda ws: ws.send_json({**START, "format": "f32le"}), "unsupported_audio", 4400),
    (lambda ws: ws.send_bytes(window(100)), "invalid_request", 4400),
    (lambda ws: ws.send_json(STOP), "invalid_request", 4400),
    (lambda ws: ws.send_text("not json"), "invalid_request", 4400),
], ids=["rate", "format", "audio-before-start", "stop-before-start", "not-json"])
def test_a_bad_start_is_refused_with_no_record(live_app, send, code, close):
    client, cfg = live_app()
    with client.websocket_connect(LIVE) as websocket:
        send(websocket)
        messages, closed = until_close(websocket)
    assert (messages, closed) == ([error_of(code, None)], close)
    no_leak(client)
    assert rows(cfg) == []


def test_the_mock_analyzer_refuses_start_with_no_record(client, config):
    with client.websocket_connect(LIVE) as websocket:
        websocket.send_json(START)
        messages, code = until_close(websocket)
    assert (messages, code) == ([error_of("analysis_unavailable", None,
                                          retry_after_s=config.analysis_retry_after_s)], 1013)
    no_leak(client)
    assert rows(config) == []


def test_a_refused_handshake_writes_no_record(client, config):
    from starlette.testclient import WebSocketDenialResponse
    with pytest.raises(WebSocketDenialResponse):
        with client.websocket_connect(LIVE, headers={"Origin": "https://evil.example"}):
            pass  # pragma: no cover
    assert rows(config) == []


# --- admission: L sessions per process --------------------------------------------------------------

def test_l_open_sessions_refuse_the_next_and_free_their_slot_at_the_end(live_app):
    client, cfg = live_app(live_sessions_max=1, live_idle_timeout_s=30)
    with client.websocket_connect(LIVE) as first:
        first_sid = started_session(first)
        with client.websocket_connect(LIVE) as second:
            messages, code = until_close(second)
        assert (messages, code) == ([error_of("analysis_unavailable", None, retry_after_s=1)], 1013)
        first.send_json(STOP)
        assert until_close(first)[1] == 1000
    no_leak(client)
    with client.websocket_connect(LIVE) as third:  # the slot came back
        third_sid = started_session(third)
        third.send_json(STOP)
        assert until_close(third)[1] == 1000
    record_of(cfg, first_sid)
    record_of(cfg, third_sid)
    assert len(rows(cfg)) == 2  # the refused socket has no record


def test_an_error_end_frees_the_slot_for_the_next_session(live_app):
    client, cfg = live_app(live_sessions_max=1)
    with client.websocket_connect(LIVE) as websocket:
        started_session(websocket)
        websocket.send_bytes(window(ERROR))
        websocket.send_json(STOP)
        assert until_close(websocket)[1] == 1011
    no_leak(client)
    with client.websocket_connect(LIVE) as websocket:
        started_session(websocket)
        websocket.send_json(STOP)
        assert until_close(websocket)[1] == 1000


def test_admission_counts_up_to_the_limit():
    admission = LiveAdmission(2)
    assert [admission.try_enter() for _ in range(3)] == [True, True, False]
    admission.leave()
    assert admission.try_enter() is True
    admission.leave()
    admission.leave()
    with pytest.raises(RuntimeError, match="twice"):
        admission.leave()


# --- the record write --------------------------------------------------------------------------------

def test_a_failed_record_write_is_logged_and_never_reaches_the_client(live_app, caplog, monkeypatch):
    caplog.set_level(logging.INFO, logger="api")
    client, cfg = live_app()

    def broken(record):
        raise StoreError("OperationalError")
    monkeypatch.setattr(client.app.state.live_repository, "add", broken)
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_bytes(window(100))
        websocket.send_json(STOP)
        messages, code = until_close(websocket)
    assert [m["type"] for m in messages] == ["window_update", "trend", "final"] and code == 1000
    wait_until(lambda: any(r.getMessage() == f"live session record not stored, session_id={sid}"
                           for r in caplog.records))
    assert rows(cfg) == []


# --- latency summary ----------------------------------------------------------------------------------

@pytest.mark.parametrize("values", [[0.0123], [0.01, 0.02], [0.5, 0.001, 0.0305, 0.2, 0.07, 0.0099, 0.11],
                                    [i / 997 for i in range(40)]])
def test_latency_percentiles_use_the_load_test_method(values):
    p50, p95, max_ms = latency_summary_ms(values)
    ms = [v * 1000 for v in values]
    assert (p50, p95, max_ms) == (round(percentile(ms, 50)), round(percentile(ms, 95)), round(max(ms)))
    assert all(type(v) is int for v in (p50, p95, max_ms))


def test_no_latency_without_a_window():
    assert latency_summary_ms([]) == (None, None, None)


# --- record writes at shutdown (app.state.live_writes, finish_record_writes) --------------------------------

def write_names(app) -> list[str]:
    return sorted(task.get_name() for task in list(app.state.live_writes))


def test_a_record_write_is_held_in_the_set_while_it_runs_and_dropped_after(live_app, monkeypatch):
    client, cfg = live_app()
    repository = client.app.state.live_repository
    original, gate = repository.add, threading.Event()

    def gated(record):
        assert gate.wait(WAIT_S)
        original(record)
    monkeypatch.setattr(repository, "add", gated)
    with client.websocket_connect(LIVE) as websocket:
        sid = started_session(websocket)
        websocket.send_json(STOP)
        assert until_close(websocket)[1] == 1000
        wait_until(lambda: write_names(client.app) == [sid])  # held (strong reference) while it runs
        gate.set()
        wait_until(lambda: write_names(client.app) == [])  # the done-callback dropped it
    assert record_of(cfg, sid).end_reason == "stopped"


@pytest.fixture
def own_app(config, control):
    """make(**changes) -> (app, entered TestClient, config); the test exits the client itself (shutdown)."""
    def make(**changes):
        cfg = dataclasses.replace(config, **{"live_idle_timeout_s": 30, "analysis_timeout_s": 1,
                                             "analysis_retry_after_s": 1, **changes})
        app = create_app(cfg, analyzer_factory=functools.partial(LiveFakeAnalyzer, str(control)))
        client = TestClient(app, base_url=HTTPS)
        client.__enter__()
        signed_in(client)
        return app, client, cfg
    return make


def test_a_record_write_pending_at_shutdown_is_stored_before_the_database_closes(own_app, monkeypatch):
    app, client, cfg = own_app()
    original = app.state.live_repository.add
    stored_at = []

    def slow(record):
        time.sleep(1.0)
        original(record)
        stored_at.append(time.monotonic())
    monkeypatch.setattr(app.state.live_repository, "add", slow)
    try:
        with client.websocket_connect(LIVE) as websocket:
            sid = started_session(websocket)
        # Leaving the socket cancels the handler; its record write is still running.
        wait_until(lambda: write_names(app) == [sid])
    finally:
        shutdown_at = time.monotonic()
        client.__exit__(None, None, None)  # lifespan shutdown: awaits the write, then closes pool and database
    assert stored_at and stored_at[0] > shutdown_at  # still pending when shutdown began
    assert write_names(app) == []
    record = record_of(cfg, sid)
    assert (record.end_reason, record.windows_total) == ("disconnected", 0)


def test_a_record_write_that_never_finishes_is_cancelled_after_the_bound_and_logged(own_app, monkeypatch, caplog):
    caplog.set_level(logging.INFO, logger="api")
    app, client, cfg = own_app(database_timeout_s=1)
    gate = threading.Event()
    monkeypatch.setattr(app.state.live_repository, "add", lambda record: gate.wait(WAIT_S))
    try:
        with client.websocket_connect(LIVE) as websocket:
            sid = started_session(websocket)
        wait_until(lambda: write_names(app) == [sid])
        line = f"live session record not stored before shutdown, session_id={sid}"

        def release_after_the_log():
            # The thread running add() cannot be cancelled; the loop's own cleanup waits for it. Release it only
            # once the lifespan has given up on it, so this shows the lifespan bound itself.
            wait_until(lambda: any(r.getMessage() == line for r in caplog.records))
            gate.set()
        watcher = threading.Thread(target=release_after_the_log, daemon=True)
        watcher.start()
        started_at = time.monotonic()
    finally:
        client.__exit__(None, None, None)
        gate.set()
    assert time.monotonic() - started_at < WAIT_S
    watcher.join(WAIT_S)
    assert [r.getMessage() for r in caplog.records].count(line) == 1
    assert rows(cfg) == []
