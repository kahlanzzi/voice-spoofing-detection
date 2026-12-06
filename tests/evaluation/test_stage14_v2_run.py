"""Stage 14 v2 lifecycle guards, using synthetic files and scores only."""
import json
from types import SimpleNamespace

import numpy as np
import pytest

from tests._torch import require_torch

torch = require_torch()

import src.evaluation.stage14_v2_run as run
from src.evaluation.robustness import RobustnessError
from src.evaluation.run_registry import RunRegistry


COMMIT = "a" * 40
MODEL_ID = "crnn-v2-seed1"


def _approval(tmp_path):
    path = tmp_path / "approval.json"
    path.write_text(json.dumps({
        "schema_version": 1, "scope": run.APPROVAL_SCOPE,
        "approved_commit": COMMIT, "h9_definition": run.H9_DEFINITION,
        "approvals": {name: f"https://example.test/review/{name.lower()}"
                      for name in run.REQUIRED_APPROVERS},
    }), encoding="utf-8")
    return path


def _gate():
    return {
        "code_commit": COMMIT, "model_id": MODEL_ID,
        "model_artifact_sha256": "b" * 64,
        "conditions": list(run.CONDITION_IDS),
        "checks": {"synthetic": {"passed": True}},
        "clean_scores": {"run_id": "c" * 32, "csv_sha256": "d" * 64},
        "counts": {"REAL": {"n": 1}},
    }


def test_approval_requires_exact_commit_and_four_references(tmp_path):
    path = _approval(tmp_path)
    assert run.validate_official_approval(path, COMMIT)["scope"] == run.APPROVAL_SCOPE
    with pytest.raises(RobustnessError, match="does not bind"):
        run.validate_official_approval(path, "f" * 40)
    record = json.loads(path.read_text(encoding="utf-8"))
    record["approvals"]["Iheb"] = "pending"
    path.write_text(json.dumps(record), encoding="utf-8")
    with pytest.raises(RobustnessError, match="real evidence"):
        run.validate_official_approval(path, COMMIT)


def test_claim_is_once_only_and_does_not_read_test_audio(tmp_path, monkeypatch):
    registry = tmp_path / "registry.jsonl"
    out = tmp_path / "run"
    approval = _approval(tmp_path)
    monkeypatch.setattr(run, "check", lambda **_kwargs: _gate())
    monkeypatch.setattr(run, "_scoring_context", lambda *_args: None)
    monkeypatch.setattr(run, "environment_record", lambda: ({"runtime": "synthetic"}, "x==1\n"))
    claim = run.claim(
        registry_path=registry, out_dir=out, results_ref="stage14/v2/run_report.json",
        approval_record=approval, v2_config=tmp_path / "v2.yaml")
    records = RunRegistry(registry).records()
    assert len(records) == 1 and records[0].run_id == claim["run_id"]
    assert records[0].status == "started"
    assert (out / run.CLAIM_JSON).is_file()
    with pytest.raises(RobustnessError, match="already exists"):
        run.claim(registry_path=registry, out_dir=out, results_ref="stage14/v2/run_report.json",
                  approval_record=approval, v2_config=tmp_path / "v2.yaml")


def test_two_cpu_score_passes_must_match(monkeypatch):
    monkeypatch.setattr(run, "model_inputs", lambda *_args: object())
    values = iter((np.array([0.2], dtype=np.float64), np.array([0.3], dtype=np.float64)))
    monkeypatch.setattr(run, "score_clips", lambda *_args: next(values))
    with pytest.raises(RobustnessError, match="differ between two CPU passes"):
        run._score_twice(SimpleNamespace(model=object(), mean=0, std=1),
                         np.zeros((1, 1)), 1, 1)


def test_score_rejects_mismatched_claim_before_test_audio(tmp_path, monkeypatch):
    out = tmp_path / "run"
    out.mkdir()
    (out / run.CLAIM_JSON).write_text(
        json.dumps({"run_id": "b" * 32, "code_commit": COMMIT}), encoding="utf-8")
    monkeypatch.setattr(run, "code_version", lambda: {"git_commit": COMMIT})
    with pytest.raises(RobustnessError, match="claim run ID"):
        run.score(root=tmp_path / "test_audio", registry_path=tmp_path / "registry.jsonl",
                  out_dir=out, run_id="c" * 32, approval_record=_approval(tmp_path),
                  v2_config=tmp_path / "v2.yaml")
    assert not (out / run.SCORING_MARKER).exists()
