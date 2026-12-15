"""tools/loadtest/live.py (P4 part 2, V1-V6) against fakes: the HTTP side through httpx.MockTransport, the
WebSocket side through a scripted /api/live server on 127.0.0.1 (no outside network). The fake follows
docs/api_design.md §4.9 and api/live_protocol.py: admission (L), ready, one window_update and trend per 2 s of
received audio, stop -> final -> 1000, and the 1009, 1013 and 4408 refusals. PACE is lowered so a test takes
seconds; the arithmetic (messages per window, latency) is the same at any pace."""
from __future__ import annotations

import argparse
import asyncio
import json
import threading
from pathlib import Path

import httpx
import numpy as np
import pytest
from websockets.asyncio.server import serve
from websockets.datastructures import Headers
from websockets.http11 import Response

from tools.loadtest import audio, host, live, runs
from tools.loadtest.results import read_records

REPO = Path(__file__).resolve().parents[2]
COOKIE = "c" * 43
PASSWORD = "a-test-password-of-enough-length"
F5 = json.loads((REPO / "docs/audit_evidence/v2_bundle/f5_record.json").read_text())["manifest_sha256"]
RID = "req_" + "0" * 32
WINDOW_BYTES = live.WINDOW_S * live.RATE * 2


def fake_http(request: httpx.Request) -> httpx.Response:
    """The §4.1, §4.3 and §4.8 answers a run needs before its sessions (as the part 1 tests' FakeApi)."""
    rid = {"X-Request-ID": RID}
    if request.url.path == "/api/session" and request.method == "POST":
        return httpx.Response(200, json={"username": "loadtest"}, headers={
            "Set-Cookie": f"vsd_session={COOKIE}; HttpOnly; Secure; SameSite=Strict; Path=/api", **rid})
    if request.url.path == "/api/session":
        return httpx.Response(204, headers=rid)
    if request.url.path == "/api/status":
        return httpx.Response(200, json={"state": "ready", "mock": False, "bundle_manifest_sha256": F5,
                                         "versions": {"model_version": "m"}, "deferral_on_fit": 0.1,
                                         "checked_at": "2026-12-14T08:00:00Z"}, headers=rid)
    if request.url.path == "/api/limits":
        return httpx.Response(200, json={"formats": ["wav", "flac", "mp3"], "max_size_bytes": 20_971_520,
                                         "max_duration_s": 60, "audio_deletion": "x"}, headers=rid)
    if request.url.path == "/api/analyses":
        request.read()
        return httpx.Response(201, json={"request_id": RID, "prediction": "authentic"}, headers=rid)
    return httpx.Response(404, json={"error": {"code": "not_found", "message": "m", "request_id": None}})


class FakeLive:
    """A scripted /api/live: L1's limits and messages, with switches for the failure cases."""

    def __init__(self, *, limit=1, cap=65_536, idle=1, max_session=4, label="authentic", fail_after=None,
                 refuse_handshake=None, ready_cap=None):
        self.limit, self.cap, self.idle, self.max_session = limit, cap, idle, max_session
        self.label, self.fail_after, self.refuse_handshake = label, fail_after, refuse_handshake
        self.ready_cap = ready_cap or cap
        self.open = 0
        self.handshakes: list[tuple[str | None, str | None]] = []

    def process_request(self, connection, request):
        self.handshakes.append((request.headers.get("Cookie"), request.headers.get("Origin")))
        if self.refuse_handshake:
            return Response(self.refuse_handshake, "Refused", Headers(), b"")
        return None

    async def error(self, ws, code, close, **extra):
        await ws.send(json.dumps({"type": "error", "error": {"code": code, "message": "m", "request_id": None},
                                  "session_id": None, **extra}))
        await ws.close(close)

    async def handler(self, ws):
        if self.open >= self.limit:
            await self.error(ws, "analysis_unavailable", 1013, retry_after_s=30)
            return
        self.open += 1
        try:
            assert json.loads(await ws.recv()) == {"type": "start", "sample_rate": 48_000, "format": "pcm_s16le"}
            await ws.send(json.dumps({"type": "ready", "session_id": "live_" + "a" * 32, "window_s": 2,
                                      "warmup_kept_windows": 3, "max_message_bytes": self.ready_cap,
                                      "idle_timeout_s": self.idle, "max_session_s": self.max_session,
                                      "is_mock": False}))
            received, window = 0, 0
            while True:
                try:
                    message = await asyncio.wait_for(ws.recv(), self.idle)
                except TimeoutError:
                    await self.error(ws, "live_idle_timeout", 4408)
                    return
                if isinstance(message, str):  # stop
                    await ws.send(json.dumps({"type": "final", "session_id": "live_" + "a" * 32,
                                              "windows_total": window, "windows_kept": window,
                                              "running_result": None}))
                    await ws.close(1000)
                    return
                if len(message) > self.cap:
                    await self.error(ws, "message_too_large", 1009)
                    return
                received += len(message)
                if received > self.max_session * live.RATE * 2:
                    await self.error(ws, "live_too_long", 4408)
                    return
                while received >= (window + 1) * WINDOW_BYTES:
                    if self.fail_after is not None and window >= self.fail_after:
                        await ws.close(1011)
                        return
                    p = None if self.label == "no_speech" else 0.1
                    await ws.send(json.dumps({"type": "window_update", "window": {
                        "index": window, "start_s": 2.0 * window, "end_s": 2.0 * (window + 1), "p": p,
                        "label": self.label}, "running_result": None}))
                    await ws.send(json.dumps({"type": "trend", "window_index": window, "last5_mean_p": None}))
                    window += 1
        finally:
            self.open -= 1


@pytest.fixture
def server():
    """Start a FakeLive on 127.0.0.1 in its own thread and event loop; yields start(fake) -> ws URL."""
    stops = []

    def start(fake: FakeLive) -> str:
        loop = asyncio.new_event_loop()
        started = threading.Event()
        holder = {}

        async def main():
            holder["stop"] = asyncio.Event()
            async with serve(fake.handler, "127.0.0.1", 0, process_request=fake.process_request) as s:
                holder["port"] = s.sockets[0].getsockname()[1]
                started.set()
                await holder["stop"].wait()
        thread = threading.Thread(target=loop.run_until_complete, args=(main(),), daemon=True)
        thread.start()
        assert started.wait(5)
        stops.append((loop, holder, thread))
        return f"ws://127.0.0.1:{holder['port']}/api/live"
    yield start
    for loop, holder, thread in stops:
        loop.call_soon_threadsafe(holder["stop"].set)
        thread.join(5)


@pytest.fixture(autouse=True)
def fast(monkeypatch):
    """Faster than real time, a short source block and small upload files (sizes are tested in the audio tests)."""
    monkeypatch.setattr(live, "PACE", 0.02)
    monkeypatch.setattr(live, "SOURCE_SECONDS", 4)
    small = {name: audio.AudioSpec(name, spec.fmt, 16_000, 1, 16_000) for name, spec in audio.SPECS.items()}
    monkeypatch.setattr(runs.audio, "SPECS", small)


def _args(tmp_path, url, *, limit=1, cap=65_536, idle=1, max_session=4, live_keys=True, **extra):
    config = {"analysis_workers": 2, "analysis_timeout_s": 30, "analysis_retry_after_s": 30,
              "analysis_worker_start_timeout_s": 20, "max_size_bytes": 20_971_520, "max_duration_s": 60,
              "formats": ["wav", "flac", "mp3"], "analyzer": "bundle", "bundle_manifest_sha256": F5}
    if live_keys:
        config |= {"live_sessions_max": limit, "live_max_message_bytes": cap, "live_window_backlog": 2,
                   "live_idle_timeout_s": idle, "live_max_session_s": max_session, "live_sample_rate_min": 8000,
                   "live_sample_rate_max": 192_000}
    else:  # a host config written on v0.2.0: host.py records the live_* keys as null
        config |= {k: None for k in host.LIVE_CONFIG_KEYS}
    path = tmp_path / "host_config.json"
    path.write_text(json.dumps({"type": "host_config", "host_label": "test host", "config": config}))
    return argparse.Namespace(base_url="https://h.ts.net", username="loadtest", password=PASSWORD,
                              host_config=path, out=tmp_path / "out", operator="t", client_label="c",
                              network="n", seed=audio.DEFAULT_SEED, allow_mock=False, allow_dirty=True,
                              transport=httpx.MockTransport(fake_http), ws_url=url, **extra)


def _records(tmp_path, measurement):
    [path] = (tmp_path / "out").glob(f"*_{measurement}.jsonl")
    return path, read_records(path)


def _sessions(records):
    return [r for r in records if r["type"] == "session"]


def test_ws_url():
    assert live.ws_url("https://vsd.example.ts.net") == "wss://vsd.example.ts.net/api/live"
    assert live.ws_url("http://localhost:8001") == "ws://localhost:8001/api/live"


def test_messages_are_100_ms_and_loop_the_source():
    pcm = bytes(range(256)) * 75  # 0.2 s of "audio": two messages, then it loops
    chunks = list(live.messages(pcm, 0.5))
    assert len(chunks) == 5 and {len(c) for c in chunks} == {9_600}
    assert chunks[2] == chunks[0] and live.WINDOW_MESSAGES == 20


def test_source_is_loud_enough_for_the_d17_energy_rule():
    """Every 20 ms frame of the live source is far above D17's -50 dBFS (configs/preprocessing.yaml "silence")."""
    samples = np.frombuffer(live.source_pcm(audio.DEFAULT_SEED), dtype="<i2").astype(np.float64) / 32768
    frames = samples[: len(samples) // 960 * 960].reshape(-1, 960)
    rms_db = 20 * np.log10(np.sqrt((frames ** 2).mean(axis=1)))
    assert rms_db.min() > -40


def test_v1_records_windows_and_latency_without_secrets(tmp_path, server):
    fake = FakeLive()
    url = server(fake)
    assert live.v1(_args(tmp_path, url, seconds=4)) == 0
    path, records = _records(tmp_path, "V1")
    text = path.read_text()
    assert COOKIE not in text and PASSWORD not in text
    assert [r["type"] for r in records[:2]] == ["header", "live_setup"]
    assert records[0]["bundle"] == "F5" and records[1]["live_config"]["live_sessions_max"] == 1
    [s] = _sessions(records)
    assert (s["close_code"], s["windows_received"], s["final"]) == (1000, 2, {"windows_total": 2, "windows_kept": 2})
    windows = [r for r in records if r["type"] == "window"]
    assert [w["index"] for w in windows] == [0, 1] and all(w["latency_s"] >= 0 for w in windows)
    assert "p" not in windows[0]  # no value or result is written
    assert fake.handshakes == [(f"vsd_session={COOKIE}", "https://h.ts.net")]
    assert records[-1]["live"]["groups"]["V1/one@1"]["window_latency_s"]["n"] == 2


def test_v3_extra_session_is_refused_with_1013(tmp_path, server):
    url = server(FakeLive(limit=2))
    assert live.v3(_args(tmp_path, url, limit=2, seconds=4)) == 0
    _, records = _records(tmp_path, "V3")
    held = [s for s in _sessions(records) if s["run_label"] == "held"]
    [extra] = [s for s in _sessions(records) if s["run_label"] == "extra"]
    assert len(held) == 2 and all(s["close_code"] == 1000 for s in held)
    assert (extra["error_code"], extra["retry_after_s"], extra["close_code"]) == ("analysis_unavailable", 30, 1013)
    assert records[-1]["extra_session_refused_1013"] is True and records[-1]["stopped"] is None


def test_v3_reads_the_refusal_even_when_the_server_closed_before_start(tmp_path, server, monkeypatch):
    """L1 sends analysis_unavailable right after accept and closes, so start can meet a closed socket (seen
    against the real L1 router on 9 Dec). The buffered error must still be recorded."""
    from websockets.asyncio.client import ClientConnection
    send = ClientConnection.send

    async def slow_start(self, message, *args, **kwargs):
        if isinstance(message, str) and '"start"' in message:
            await asyncio.sleep(0.3)  # the server's error and close arrive first
        return await send(self, message, *args, **kwargs)
    monkeypatch.setattr(ClientConnection, "send", slow_start)
    url = server(FakeLive(limit=1))
    assert live.v3(_args(tmp_path, url, limit=1, seconds=4)) == 0
    _, records = _records(tmp_path, "V3")
    [extra] = [s for s in _sessions(records) if s["run_label"] == "extra"]
    assert (extra["error_code"], extra["retry_after_s"], extra["close_code"]) == ("analysis_unavailable", 30, 1013)


def test_v4_message_cap(tmp_path, server):
    url = server(FakeLive(cap=20_000))
    assert live.v4(_args(tmp_path, url, cap=20_000)) == 0
    _, records = _records(tmp_path, "V4")
    [s] = _sessions(records)
    assert (s["error_code"], s["close_code"]) == ("message_too_large", 1009)
    assert records[-1]["cap_refused_1009"] is True


def test_v5_session_limit(tmp_path, server):
    url = server(FakeLive(max_session=4))
    assert live.v5(_args(tmp_path, url, max_session=4)) == 0
    _, records = _records(tmp_path, "V5")
    [s] = _sessions(records)
    assert (s["error_code"], s["close_code"], s["windows_received"]) == ("live_too_long", 4408, 2)
    assert records[-1]["too_long_4408"] is True and records[-1]["first_minute_latency_s"]["n"] == 2


def test_v6_idle_limit(tmp_path, server):
    url = server(FakeLive(idle=1))
    assert live.v6(_args(tmp_path, url, idle=1, audio_seconds=2)) == 0
    _, records = _records(tmp_path, "V6")
    [s] = _sessions(records)
    assert (s["error_code"], s["close_code"]) == ("live_idle_timeout", 4408)
    assert 0.5 < records[-1]["error_after_last_audio_s"] < 5


def test_v2_alone_then_mixed_with_uploads_at_k(tmp_path, server):
    url = server(FakeLive(limit=2))
    args = _args(tmp_path, url, limit=2, levels=[1, 2], level_seconds=4, pause_seconds=0,
                 phases=["alone", "mixed"])
    assert live.v2(args) == 0
    _, records = _records(tmp_path, "V2")
    groups = records[-1]["live"]["groups"]
    assert {k: g["sessions"] for k, g in groups.items()} == {"V2/alone@1": 1, "V2/alone@2": 2, "V2/mixed@1": 1,
                                                             "V2/mixed@2": 2}
    uploads = [r for r in records if r["type"] == "request"]
    assert uploads and {r["phase"] for r in uploads} == {"mixed"} and {r["level"] for r in uploads} == {2}


def test_v2_refuses_a_level_above_l(tmp_path, server):
    url = server(FakeLive(limit=1))
    args = _args(tmp_path, url, limit=1, levels=[1, 2, 3], level_seconds=4, pause_seconds=0, phases=["alone"])
    assert live.v2(args) == 1
    _, records = _records(tmp_path, "V2")
    assert "live_sessions_max" in records[-1]["stopped"] and not _sessions(records)


def test_v2_alone_refusal_at_admission_stops_the_run(tmp_path, server):
    # The host config says L = 2 but the server admits one session: level 2's second session is refused.
    url = server(FakeLive(limit=1))
    args = _args(tmp_path, url, limit=2, levels=[1, 2], level_seconds=4, pause_seconds=0, phases=["alone", "mixed"])
    assert live.v2(args) == 1
    _, records = _records(tmp_path, "V2")
    refused = [s for s in _sessions(records) if s["error_code"] == "analysis_unavailable"]
    assert refused and refused[0]["run_label"] == "alone" and refused[0]["close_code"] == 1013
    assert "refused at admission" in records[-1]["stopped"]
    assert not [s for s in _sessions(records) if s["run_label"] == "mixed"]  # stopped before the mixed phase


def test_v2_mixed_refusal_is_a_result_not_a_stop(tmp_path, server):
    url = server(FakeLive(limit=1))
    args = _args(tmp_path, url, limit=2, levels=[2], level_seconds=4, pause_seconds=0, phases=["mixed"])
    assert live.v2(args) == 0
    _, records = _records(tmp_path, "V2")
    refused = [s for s in _sessions(records) if s["error_code"] == "analysis_unavailable"]
    assert refused and refused[0]["close_code"] == 1013 and records[-1]["stopped"] is None


def test_no_speech_window_stops_the_run(tmp_path, server):
    url = server(FakeLive(label="no_speech"))
    assert live.v1(_args(tmp_path, url, seconds=8)) == 1
    _, records = _records(tmp_path, "V1")
    assert "no_speech" in records[-1]["stopped"]
    assert _sessions(records)[0]["stopped_by_tool"] is True  # the sender stopped early and sent stop


def test_server_failure_close_stops_the_run(tmp_path, server):
    url = server(FakeLive(fail_after=1))
    assert live.v1(_args(tmp_path, url, seconds=8)) == 1
    _, records = _records(tmp_path, "V1")
    assert _sessions(records)[0]["close_code"] == 1011 and "1011" in records[-1]["stopped"]


def test_refused_handshake_stops_the_run(tmp_path, server):
    url = server(FakeLive(refuse_handshake=403))
    assert live.v1(_args(tmp_path, url, seconds=4)) == 1
    _, records = _records(tmp_path, "V1")
    assert _sessions(records)[0]["handshake_status"] == 403 and "403" in records[-1]["stopped"]


def test_ready_that_differs_from_the_host_config_stops_the_run(tmp_path, server):
    url = server(FakeLive(ready_cap=32_768))
    assert live.v1(_args(tmp_path, url, cap=65_536, seconds=4)) == 1
    _, records = _records(tmp_path, "V1")
    assert "max_message_bytes" in records[-1]["stopped"]


def test_host_config_from_v0_2_0_stops_before_sign_in(tmp_path, server):
    args = _args(tmp_path, "ws://127.0.0.1:9/api/live", live_keys=False, seconds=4)
    seen = []
    args.transport = httpx.MockTransport(lambda r: seen.append(r) or fake_http(r))
    with pytest.raises(SystemExit, match="live_sessions_max"):
        live.v1(args)
    assert seen == [] and not (tmp_path / "out").exists()


def test_part_1_still_reads_a_host_config_with_null_live_keys(tmp_path):
    """host.py now writes the live_* keys (null on v0.2.0); part 1's checks must not change."""
    args = _args(tmp_path, None, live_keys=False)
    assert runs.load_host_config(args.host_config)["config"]["live_sessions_max"] is None
    assert runs.preflight(args) == 0


def test_summarize_groups_by_measurement_label_and_level():
    def s(close, code=None, label="alone", level=2, retry=None):
        return {"type": "session", "measurement": "V2", "run_label": label, "level": level, "close_code": close,
                "error_code": code, "windows_received": 3, "no_speech_windows": 0, "retry_after_s": retry}
    records = [s(1000), s(1013, "live_overloaded"), s(1013, "analysis_unavailable", "extra", 2, 30),
               {"type": "window", "measurement": "V2", "run_label": "alone", "level": 2, "latency_s": 0.4},
               {"type": "window", "measurement": "V2", "run_label": "alone", "level": 2, "latency_s": 0.6}]
    g = live.summarize(records)["groups"]
    assert g["V2/alone@2"]["by_close"] == {"1000": 1, "1013/live_overloaded": 1}
    assert g["V2/alone@2"]["window_latency_s"]["p50"] == pytest.approx(0.5)
    assert g["V2/extra@2"]["retry_after_s"] == [30]
