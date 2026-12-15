"""Synthetic inputs and aggregate evidence only; never model/audio access."""
import csv
import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pytest

from src.evaluation.clip_scores import read_clip_scores, write_clip_scores
from src.evaluation.error_analysis import score_diagnostics
from src.evaluation import stage16_report as report


@pytest.fixture
def baseline(tmp_path):
    folder = tmp_path / "scores"
    folder.mkdir()
    write_clip_scores(folder, evaluation_purpose="stage11_test", run_id="a" * 32, model_id="baseline-v1",
                      model_role="baseline", model_artifact_sha256="b" * 64, manifest_sha256="c" * 64,
                      clip_id=["a.wav", "b.wav"], label=["REAL", "FAKE"], group_id=["1", "2"],
                      raw_score=[-1., 1.], prediction=["authentic", "synthetic"])
    scores = read_clip_scores(folder, "baseline-v1")
    metrics = {"inputs": {"clip_scores": {"baseline-v1": {
        "csv_sha256": report.sha256(folder / "baseline-v1.csv"),
        "sidecar_sha256": report.sha256(folder / "baseline-v1.json")}}},
        "models": {"baseline-v1": {"frozen": {"threshold_on_raw_score": 0.}}}}
    return folder, scores, metrics


def test_baseline_round_trip_is_bound_to_accepted_hashes(baseline):
    folder, reference, metrics = baseline
    scores, threshold, provenance = report.verify_baseline(folder, reference, metrics)
    assert scores.clip_id == reference.clip_id and scores.p is None
    assert threshold == 0
    assert provenance["csv_sha256"] == metrics["inputs"]["clip_scores"]["baseline-v1"]["csv_sha256"]


@pytest.mark.parametrize("suffix", ["csv", "json"])
def test_baseline_tampering_stops_reporting(baseline, suffix):
    folder, reference, metrics = baseline
    with (folder / f"baseline-v1.{suffix}").open("ab") as handle:
        handle.write(b" ")
    with pytest.raises(ValueError, match="hash mismatch"):
        report.verify_baseline(folder, reference, metrics)


def test_baseline_wrong_threshold_is_refused(baseline):
    folder, reference, metrics = baseline
    metrics["models"]["baseline-v1"]["frozen"]["threshold_on_raw_score"] = 2
    with pytest.raises(ValueError, match="frozen D29"):
        report.verify_baseline(folder, reference, metrics)


def test_baseline_wrong_run_is_refused(baseline):
    folder, reference, metrics = baseline
    reference.metadata["run_id"] = "f" * 32
    with pytest.raises(ValueError, match="run identity"):
        report.verify_baseline(folder, reference, metrics)


def test_baseline_wrong_membership_is_refused(baseline):
    folder, reference, metrics = baseline
    bad = SimpleNamespace(clip_id=("c.wav", "d.wav"), label=reference.label, group_id=reference.group_id)
    with pytest.raises(ValueError, match="row identities"):
        report.verify_baseline(folder, bad, metrics)


def test_build_report_joins_only_verified_rows_and_marks_missing_cues(baseline, tmp_path, monkeypatch):
    folder, reference, metrics = baseline
    root = tmp_path / "repo"
    (root / "evidence").mkdir(parents=True)
    metrics.update(run={"dataset": "for", "split": "test"}, hypotheses={"H5": {"outcome": "not supported"}})
    (root / "evidence/metrics_report.json").write_text(json.dumps(metrics))
    manifest = root / "data/manifests/for2sec_frozen_manifest.csv"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("path,subgroup\na.wav,REAL\nb.wav,FAKE_other\nunrelated.wav,FAKE_mp3\n")
    monkeypatch.setattr(report, "REPO", root)
    monkeypatch.setattr(report, "SOURCES", {"v1": {"evidence": "evidence", "metrics_sha256": "d" * 64}, "v2": {}})
    monkeypatch.setattr(report, "load_accepted_scores", lambda *a: (reference, SimpleNamespace(threshold=0.), {}))
    data = report.build_report(v1_scores=folder, v2_scores=folder, baseline_scores=folder)
    assert all(model["overall"]["n"] == 2 for model in data["models"].values())
    assert data["H5_v1"]["accepted_result"]["outcome"] == "not supported"
    assert set(data["pending"]) == {"H7", "D43"}
    assert data["speaker_analysis"]["status"] == "unavailable"


def test_export_aggregate_hashes_and_refusal_to_overwrite(baseline, tmp_path, monkeypatch):
    _, scores, _ = baseline
    data = {"models": {"baseline-v1": score_diagnostics(scores, 0., ["REAL", "FAKE_other"])},
            "H5_v1": {"accepted_result": {"outcome": "not supported", "estimate": 0, "ci": {"low": 0, "high": 0}}}}
    monkeypatch.setattr(report, "subprocess", SimpleNamespace(
        check_output=lambda args, **kw: "a" * 40 if "rev-parse" in args else ""))
    out = tmp_path / "output"
    report.write_report(data, out)
    for line in (out / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ")
        assert report.sha256(out / name) == digest
    payload = (out / "error_report.json").read_bytes()
    assert b"a.wav" not in payload and b"\r" not in payload
    with (out / "error_slices.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 6
    with pytest.raises(ValueError, match="new and outside"):
        report.write_report(data, out)


def test_dirty_checkout_never_creates_output(tmp_path, monkeypatch):
    monkeypatch.setattr(report, "subprocess", SimpleNamespace(check_output=lambda *a, **kw: " M changed"))
    out = tmp_path / "new-output"
    with pytest.raises(ValueError, match="clean committed"):
        report.write_report({}, out)
    assert not out.exists()


def test_committed_score_only_artifacts_are_bound_and_not_final():
    root = report.REPO / "docs/audit_evidence/stage16_for"
    for line in (root / "SHA256SUMS.txt").read_text().splitlines():
        digest, name = line.split("  ")
        assert Path(name).name == name
        assert report.sha256(root / name) == digest
    data = json.loads((root / "error_report.json").read_text())
    assert set(data["pending"]) == {"H7", "D43"}
    assert data["speaker_analysis"]["status"] == "unavailable"
    for model in data["models"].values():
        total = model["overall"]
        assert total["n"] == 2658
        assert total["n_spoof"] == 1338 and total["n_bonafide"] == 1320
        assert sum(row["n"] for row in model["subgroups"].values()) == 2658
        assert sum(row["n"] for row in model["deferral"].values()) == 2658
        if "bins" in model["confidence"]:
            assert sum(row["n"] for row in model["confidence"]["bins"]) == 2658
        assert total["n_non_deferred"] + total["n_deferred"] == 2658
