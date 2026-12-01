"""tools/loadtest client, runs and results against a fake server (httpx.MockTransport): no network."""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import httpx
import numpy as np
import pytest

from tools.loadtest import audio, runs
from tools.loadtest.client import Session, classify, origin_of, window_counts
from tools.loadtest.results import check_out_dir, percentile, read_records

REPO = Path(__file__).resolve().parents[2]
COOKIE = "c" * 43
PASSWORD = "a-test-password-of-enough-length"
F5 = json.loads((REPO / "docs/audit_evidence/v2_bundle/f5_record.json").read_text())["manifest_sha256"]
RID = "req_" + "0" * 32


def error(status, code, request_id=None, headers=None):
    return httpx.Response(status, json={"error": {"code": code, "message": "m", "request_id": request_id}},
                          headers=headers or {})


class FakeApi:
    """The §4.1-4.3 and §4.8 answers the tool needs; records what each request carried."""

    def __init__(self, upload_answers=None, status=None):
        self.requests: list[httpx.Request] = []
        self.upload_answers = list(upload_answers or [])
        self.status = status or {"state": "ready", "mock": False, "bundle_manifest_sha256": F5,
                                 "versions": {"model_version": "m"}, "deferral_on_fit": 0.1,
                                 "checked_at": "2026-12-07T09:00:00Z"}

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        rid = {"X-Request-ID": RID}
        if request.url.path == "/api/session" and request.method == "POST":
            return httpx.Response(200, json={"username": "loadtest"}, headers={
                "Set-Cookie": f"vsd_session={COOKIE}; HttpOnly; Secure; SameSite=Strict; Path=/api", **rid})
        if request.url.path == "/api/session" and request.method == "DELETE":
            return httpx.Response(204, headers=rid)
        if request.url.path == "/api/status":
            return httpx.Response(200, json=self.status, headers=rid)
        if request.url.path == "/api/limits":
            return httpx.Response(200, json={"formats": ["wav", "flac", "mp3"], "max_size_bytes": 20_971_520,
                                             "max_duration_s": 60, "audio_deletion": "x"}, headers=rid)
        if request.url.path == "/api/analyses":
            request.read()
            if self.upload_answers:
                return self.upload_answers.pop(0)
            return httpx.Response(201, json={"request_id": RID, "prediction": "authentic"}, headers=rid)
        return error(404, "not_found")


def test_origin_of():
    assert origin_of("https://vsd.example.ts.net") == "https://vsd.example.ts.net"
    assert origin_of("http://localhost:8001/") == "http://localhost:8001"
    for bad in ("https://h/api", "ftp://h", "http://vsd.example.ts.net"):
        with pytest.raises(SystemExit):
            origin_of(bad)


def test_classify_api_nginx_edge():
    assert classify(error(503, "analysis_unavailable", RID, {"X-Request-ID": RID, "Retry-After": "30"})) == "api"
    assert classify(error(503, "analysis_unavailable", None, {"Retry-After": "30"})) == "nginx"  # nginx.conf @unavailable
    assert classify(httpx.Response(502, text="<html>Bad Gateway</html>")) == "edge"


def test_window_counts():
    assert window_counts({"request_id": RID}) == (None, None)  # before D63
    windows = [{"label": "authentic", "p": 0.1}, {"label": "no_speech", "p": None}]
    assert window_counts({"windows": windows}) == (2, 1)


def test_sign_in_keeps_the_cookie_and_sends_origin():
    api = FakeApi()
    session = Session.sign_in("https://vsd.example.ts.net", "loadtest", PASSWORD, transport=httpx.MockTransport(api))
    assert session.cookie == COOKIE
    assert api.requests[0].headers["origin"] == "https://vsd.example.ts.net"
    assert json.loads(api.requests[0].content) == {"username": "loadtest", "password": PASSWORD}


def test_sign_in_refused_stops():
    transport = httpx.MockTransport(lambda r: error(401, "invalid_credentials", None, {"X-Request-ID": RID}))
    with pytest.raises(SystemExit, match="invalid_credentials"):
        Session.sign_in("https://vsd.example.ts.net", "loadtest", "wrong", transport=transport)


def test_upload_request_and_record():
    api = FakeApi([error(503, "analysis_unavailable", RID, {"X-Request-ID": RID, "Retry-After": "30"})])
    session = Session("https://h.ts.net", "https://h.ts.net", COOKIE, httpx.MockTransport(api))
    f = audio.make(audio.SPECS["short_wav"])
    with session.client() as http:
        refused = session.upload(http, f)
        ok = session.upload(http, f)
    req = api.requests[0]
    assert req.headers["origin"] == "https://h.ts.net"
    assert req.headers["cookie"] == f"vsd_session={COOKIE}"
    assert int(req.headers["content-length"]) == len(req.content)
    assert b'filename="upload.wav"' in req.content and f.data in req.content
    assert refused | {"latency_s": 0, "send_s": 0, "started_utc": ""} == {
        "type": "request", "file": "short_wav", "started_utc": "", "status": 503, "source": "api",
        "error_code": "analysis_unavailable", "latency_s": 0, "send_s": 0, "request_id": RID,
        "x_request_id": RID, "retry_after": "30", "windows": None, "no_speech_windows": None}
    assert (ok["status"], ok["request_id"], ok["error_code"]) == (201, RID, None)


def test_network_failure_is_a_record_not_a_crash():
    def boom(request):
        raise httpx.ConnectError("down")
    session = Session("https://h.ts.net", "https://h.ts.net", COOKIE, httpx.MockTransport(boom))
    with session.client() as http:
        record = session.upload(http, audio.make(audio.SPECS["short_wav"]))
    assert (record["status"], record["source"], record["error_code"]) == (None, "network", "ConnectError")


def test_percentile_matches_numpy():
    values = [0.3, 1.2, 0.7, 5.0, 2.2, 0.1, 3.3]
    for q in (0, 50, 95, 99, 100):
        assert percentile(values, q) == pytest.approx(float(np.percentile(values, q)))
    assert percentile([], 50) is None


def test_out_dir_must_be_outside_the_repo(tmp_path):
    with pytest.raises(SystemExit):
        check_out_dir(REPO / "results")
    assert check_out_dir(tmp_path / "p4").is_dir()


def test_summarize_counts_and_u4():
    def rec(status, source, latency, level=2, code=None):
        return {"type": "request", "file": "max_wav", "status": status, "source": source, "error_code": code,
                "latency_s": latency, "send_s": 0.1, "level": level, "level_seconds": 300, "request_id": RID}
    records = [rec(201, "api", 3.0), rec(201, "api", 5.0), rec(503, "nginx", 60.0, code="analysis_unavailable"),
               rec(504, "api", 30.0, code="analysis_timeout"), rec(201, "api", 9.0, level=3)]
    s = runs.summarize(records, k=2)
    g = s["groups"]["max_wav@2"]
    assert g["by_status"] == {"201/api": 2, "503/nginx/analysis_unavailable": 1, "504/api/analysis_timeout": 1}
    assert g["completed_per_minute"] == pytest.approx(2 / 5)
    assert s["u4"]["largest_201_latency_at_k_s"] == 5.0
    assert [t["status"] for t in s["u4"]["timeouts_504_or_nginx_503"]] == [503, 504]


def _args(tmp_path, transport, **extra):
    host = tmp_path / "host_config.json"
    host.write_text(json.dumps({"type": "host_config", "host_label": "test host", "config": {
        "analysis_workers": 2, "analysis_timeout_s": 30, "analysis_retry_after_s": 30,
        "analysis_worker_start_timeout_s": 20, "max_size_bytes": 20_971_520, "max_duration_s": 60,
        "formats": ["wav", "flac", "mp3"], "analyzer": "bundle", "bundle_manifest_sha256": F5}}))
    return argparse.Namespace(base_url="https://h.ts.net", username="loadtest", password=PASSWORD,
                              host_config=host, out=tmp_path / "out", operator="t", client_label="c",
                              network="n", seed=audio.DEFAULT_SEED, allow_mock=False, allow_dirty=True,
                              transport=transport, **extra)


@pytest.fixture
def small_files(monkeypatch):
    """Short stand-ins for the large files, so the run tests stay fast (sizes are tested in the audio tests)."""
    small = {name: audio.AudioSpec(name, spec.fmt, 16_000, 1, 16_000) for name, spec in audio.SPECS.items()}
    monkeypatch.setattr(runs.audio, "SPECS", small)


def test_preflight_writes_a_header_and_no_secret(tmp_path, small_files):
    api = FakeApi()
    assert runs.preflight(_args(tmp_path, httpx.MockTransport(api))) == 0
    [path] = (tmp_path / "out").glob("*_preflight.jsonl")
    text = path.read_text()
    assert COOKIE not in text and PASSWORD not in text
    records = read_records(path)
    header = records[0]
    assert header["bundle"] == "F5" and header["status"]["mock"] is False
    assert header["host_config"]["config"]["analysis_workers"] == 2
    assert {r["type"] for r in records} == {"header", "request", "summary"}
    assert api.requests[-1].method == "DELETE"  # signed out at the end


@pytest.mark.parametrize("status", [
    {"state": "ready", "mock": True, "bundle_manifest_sha256": None},
    {"state": "ready", "mock": False, "bundle_manifest_sha256": "0" * 64},
    {"state": "degraded", "mock": False, "bundle_manifest_sha256": F5},
])
def test_preflight_stops_on_mock_unknown_bundle_or_not_ready(tmp_path, small_files, status):
    with pytest.raises(SystemExit, match="preflight stops the run"):
        runs.preflight(_args(tmp_path, httpx.MockTransport(FakeApi(status=status))))


def test_twenty_consecutive_5xx_stop_the_run(tmp_path, small_files):
    answers = [error(503, "analysis_unavailable", None, {"Retry-After": "0"}) for _ in range(30)]
    args = _args(tmp_path, httpx.MockTransport(FakeApi(answers)), repeats=30)
    assert runs.u1(args) == 1
    [path] = (tmp_path / "out").glob("*_U1.jsonl")
    records = read_records(path)
    assert sum(r["type"] == "request" for r in records) == runs.STOP_AFTER_5XX
    assert "consecutive" in records[-1]["stopped"]


def test_no_speech_window_in_a_201_stops_the_run(tmp_path, small_files):
    body = {"request_id": RID, "windows": [{"label": "authentic", "p": 0.1}, {"label": "no_speech", "p": None}]}
    answers = [httpx.Response(201, json=body, headers={"X-Request-ID": RID})]
    assert runs.preflight(_args(tmp_path, httpx.MockTransport(FakeApi(answers)))) == 1


def test_u3_sends_k_plus_one_together(tmp_path, small_files):
    api = FakeApi()
    assert runs.u3(_args(tmp_path, httpx.MockTransport(api), rounds=1, pause_seconds=0)) == 0
    assert sum(r.url.path == "/api/analyses" for r in api.requests) == 3


def test_summary_is_written_even_if_sign_out_fails(tmp_path, small_files):
    api = FakeApi()

    def flaky(request):
        if request.method == "DELETE":
            raise httpx.ConnectError("api restarting")
        return api(request)
    assert runs.preflight(_args(tmp_path, httpx.MockTransport(flaky))) == 0
    [path] = (tmp_path / "out").glob("*_preflight.jsonl")
    assert read_records(path)[-1]["type"] == "summary"
