"""D63 through the API (ADR 0016; docs/api_design.md §4.3-4.5, §5, §6): 422 no_speech end to end, the mock's null
D63 fields, a real-shaped outcome through POST, GET by ID and History, and invalid outcomes. The analyzers here
are test stand-ins in spawned workers; the real bundle path is tests/api/test_api_bundle_d63.py (torch)."""
from __future__ import annotations

import dataclasses
import functools
import logging
import os

import pytest
from fastapi.testclient import TestClient
from pydantic import ValidationError

from api.analyzer import AnalysisOutcome
from api.main import create_app
from api.schemas import AnalysisDetail, AnalysisSummary, AnalysisWindow
from tests.api._analyzers import FakeAnalyzer, ScriptedAnalyzer, started
from tests.api.conftest import HTTPS, audio_bytes, signed_in

URL = "/api/analyses"
SECRET_NAME = "caller-secret-name-7731"
SECTION_11 = {"prediction", "confidence", "risk_level", "model_version", "profile_version",
              "policy_version", "request_id", "notice"}
SUMMARY_D63 = {"spoof_probability", "threshold", "uncertain_band", "policy_provenance"}
SHA = "64d7464e" + "ab" * 28

WINDOWS = [
    {"index": 0, "start_s": 0.0, "end_s": 2.0, "p": None, "label": "no_speech"},
    {"index": 1, "start_s": 2.0, "end_s": 4.0, "p": 0.1, "label": "authentic"},
    {"index": 2, "start_s": 4.0, "end_s": 6.0, "p": 1 / 3, "label": "authentic"},
]
MEAN = (0.1 + 1 / 3) / 2
REAL = AnalysisOutcome(
    prediction="authentic", confidence=round(max(MEAN, 1 - MEAN), 2), risk_level="LOW", model_version="crnn-v2",
    profile_version="preprocessing-v1", policy_version="risk-v2", spoof_probability=MEAN, threshold=0.633,
    half_width=0.364, target_deferral=0.1, deferral_on_fit=0.0993, n_spoof_fit=100, n_bonafide_fit=120,
    bundle_manifest_sha256=SHA, windows=WINDOWS)


@pytest.fixture
def control(tmp_path):
    folder = tmp_path / "control"
    folder.mkdir()
    return folder


@pytest.fixture
def app_with(config):
    clients = []

    def make(analyzer_factory=None, **changes):
        cfg = dataclasses.replace(config, **changes)
        client = TestClient(create_app(cfg, analyzer_factory=analyzer_factory), base_url=HTTPS)
        client.__enter__()
        clients.append(client)
        signed_in(client)
        return client, cfg

    yield make
    for client in clients:
        client.__exit__(None, None, None)


def upload(client, name="call.wav"):
    return client.post(URL, files={"file": (name, audio_bytes(), "audio/wav")})


# --- 422 no_speech ----------------------------------------------------------------------------------

def test_no_speech_is_422_stores_nothing_logs_one_line_and_keeps_the_worker(app_with, control, caplog):
    caplog.set_level(logging.DEBUG)
    client, cfg = app_with(functools.partial(ScriptedAnalyzer, str(control)), analysis_workers=1)
    pids = client.app.state.pool.worker_pids()
    (control / "mode").write_text("no_speech")
    caplog.clear()
    response = upload(client, f"{SECRET_NAME}.wav")

    assert response.status_code == 422
    body = response.json()
    request_id = body["error"]["request_id"]
    assert body == {"error": {"code": "no_speech", "request_id": request_id,
                              "message": "The recording has no two-second window with enough speech to analyse."}}
    assert request_id == response.headers["x-request-id"]
    assert "location" not in response.headers
    assert client.app.state.repository.count() == 0
    assert client.get(f"{URL}/{request_id}").status_code == 404
    assert os.listdir(cfg.temp_dir) == []

    lines = [r for r in caplog.records if r.name == "api"]
    assert [r.getMessage() for r in lines] == [f"analysis rejected: request_id={request_id} error=no_speech"]
    assert lines[0].levelno == logging.INFO and lines[0].exc_info is None
    assert "Traceback" not in caplog.text and SECRET_NAME not in caplog.text

    (control / "mode").unlink()  # the same worker serves the next upload
    assert upload(client).status_code == 201
    assert client.app.state.pool.worker_pids() == pids
    assert {path.name.split("_")[1] for path in started(control)} == {str(pid) for pid in pids}


# --- mock: every D63 field null ---------------------------------------------------------------------

def test_mock_results_store_and_return_null_d63_fields(client):
    posted = upload(client)
    assert posted.status_code == 201
    body = posted.json()
    assert set(body) == SECTION_11 | SUMMARY_D63 | {"windows"}
    assert all(body[k] is None for k in SUMMARY_D63 | {"windows"})
    stored = client.app.state.repository.get(body["request_id"])
    assert all(getattr(stored, f.name) is None for f in dataclasses.fields(stored)[11:])
    detail = client.get(posted.headers["location"]).json()
    assert detail["analysis"] == body
    (item,) = client.get(URL).json()["items"]
    assert set(item["analysis"]) == SECTION_11 | SUMMARY_D63
    assert all(item["analysis"][k] is None for k in SUMMARY_D63)


# --- a real-shaped result: POST, GET by ID, History ------------------------------------------------

def test_a_real_result_returns_the_detail_and_stores_it_whole(app_with):
    client, _ = app_with(functools.partial(FakeAnalyzer, outcome=REAL, info_overrides={"mock": False}))
    posted = upload(client)
    assert posted.status_code == 201, posted.text
    body = posted.json()
    assert body["spoof_probability"] == MEAN
    assert body["threshold"] == 0.633
    assert body["uncertain_band"] == [0.633 - 0.364, 0.633 + 0.364]  # server-computed, the three_way bounds
    assert body["policy_provenance"] == {
        "threshold": 0.633, "half_width": 0.364, "target_deferral": 0.1, "deferral_on_fit": 0.0993,
        "n_spoof_fit": 100, "n_bonafide_fit": 120, "model_version": "crnn-v2", "bundle_manifest_sha256": SHA}
    assert body["windows"] == WINDOWS
    assert body["windows"][2]["p"].hex() == (1 / 3).hex()

    stored = client.app.state.repository.get(body["request_id"])
    assert (stored.spoof_probability, stored.windows_json, stored.windows_schema_version) == (MEAN, WINDOWS, 1)
    assert stored.bundle_manifest_sha256 == SHA and stored.is_mock is False

    detail = client.get(posted.headers["location"]).json()
    assert detail["analysis"] == body  # GET by ID returns what POST returned

    (item,) = client.get(URL).json()["items"]
    assert "windows" not in item["analysis"]  # History list items omit windows (§4.4)
    assert item["analysis"] == {k: v for k, v in body.items() if k != "windows"}


@pytest.mark.parametrize("change", [
    {"windows": None},  # probability without windows
    {"spoof_probability": None},  # windows without probability
    {"bundle_manifest_sha256": None},
    {"windows": [{**WINDOWS[0], "p": 0.2}]},  # p with no_speech
    {"windows": []},
], ids=["no-windows", "no-probability", "no-hash", "p-with-no-speech", "empty-windows"])
def test_an_invalid_d63_outcome_is_500_and_stores_nothing(app_with, change):
    client, cfg = app_with(functools.partial(FakeAnalyzer, outcome=dataclasses.replace(REAL, **change)))
    response = upload(client)
    assert response.status_code == 500
    assert response.json()["error"]["code"] == "internal_error"
    assert client.app.state.repository.count() == 0
    assert os.listdir(cfg.temp_dir) == []


# --- shapes (no database) ----------------------------------------------------------------------------

def test_analysis_window_p_is_null_if_and_only_if_no_speech():
    AnalysisWindow(**WINDOWS[0])
    AnalysisWindow(**WINDOWS[1])
    for bad in ({**WINDOWS[0], "p": 0.5}, {**WINDOWS[1], "p": None}, {**WINDOWS[1], "p": 1.5}):
        with pytest.raises(ValidationError):
            AnalysisWindow(**bad)
    with pytest.raises(ValidationError):  # p is required, never omitted
        AnalysisWindow(**{k: v for k, v in WINDOWS[1].items() if k != "p"})


def test_summary_and_detail_fields_are_all_set_or_all_null():
    base = {"prediction": "authentic", "confidence": 0.78, "risk_level": "LOW", "model_version": "m",
            "profile_version": "p", "policy_version": "r", "request_id": "req_" + "0" * 32, "notice": "n"}
    nulls = dict.fromkeys(SUMMARY_D63)
    AnalysisSummary(**base, **nulls)
    AnalysisDetail(**base, **nulls, windows=None)
    with pytest.raises(ValidationError):
        AnalysisSummary(**base, **{**nulls, "spoof_probability": 0.2})
    with pytest.raises(ValidationError):
        AnalysisDetail(**base, **nulls, windows=WINDOWS)
