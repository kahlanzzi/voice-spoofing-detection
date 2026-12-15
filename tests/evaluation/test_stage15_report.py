"""Synthetic stored scores only: integrity failures and aggregate reporting."""
import csv
import json
from pathlib import Path
from types import SimpleNamespace
import xml.etree.ElementTree as ET

import numpy as np
import pytest

from src.evaluation.clip_scores import write_clip_scores
from src.evaluation import stage15_report as report
from src.risk.decisions import three_way_decisions
from src.risk.policy import RiskPolicy


@pytest.fixture
def accepted(tmp_path, monkeypatch):
    root = tmp_path / "repo"
    manifest = root / "data/manifests/for2sec_frozen_manifest.csv"
    manifest.parent.mkdir(parents=True)
    manifest.write_text("path,label,group,split\na.wav,REAL,1,test\nb.wav,FAKE,2,test\n", encoding="utf-8", newline="\n")
    policy_text = (report.REPO / report.SOURCES["v1"]["policy"]).read_text(encoding="utf-8")
    (root / "policy.json").write_text(policy_text, encoding="utf-8")
    policy = RiskPolicy.from_json(policy_text)
    folder = tmp_path / "scores"
    folder.mkdir()
    raw = np.array([-2., 2.])
    p = policy.calibration.transform(raw)
    write_clip_scores(folder, evaluation_purpose="stage11_test", run_id="a" * 32,
                      model_id="cnn-v1-seed0", model_role="cnn_bundle_seed",
                      model_artifact_sha256="b" * 64, manifest_sha256=report.sha256(manifest),
                      clip_id=["a.wav", "b.wav"], label=["REAL", "FAKE"], group_id=["1", "2"],
                      raw_score=raw, p=p, prediction=three_way_decisions(p, policy.threshold, policy.half_width))
    metrics = {
        "run": {"dataset": "for", "split": "test", "evaluation_purpose": "stage11_test",
                "bundle_model_id": "cnn-v1-seed0", "run_id": "a" * 32, "n_clips": 2, "code_commit": "c" * 40},
        "checks": {"identity": {"passed": True}},
        "inputs": {"manifest_sha256": report.sha256(manifest), "risk_policy_sha256": report.sha256(root / "policy.json"),
                   "clip_scores": {"cnn-v1-seed0": {"csv_sha256": report.sha256(folder / "cnn-v1-seed0.csv"),
                                                    "sidecar_sha256": report.sha256(folder / "cnn-v1-seed0.json")}}}}
    metrics_path = root / "evidence/metrics_report.json"
    metrics_path.parent.mkdir()
    metrics_path.write_text(json.dumps(metrics), encoding="utf-8")
    source = {"evidence": "evidence", "metrics_sha256": report.sha256(metrics_path), "policy": "policy.json",
              "model_id": "cnn-v1-seed0", "role": "cnn_bundle_seed"}
    monkeypatch.setattr(report, "REPO", root)
    return folder, source, metrics_path


def test_load_accepts_hash_bound_scores_and_produces_valid_counts(accepted):
    folder, source, _ = accepted
    scores, policy, provenance = report.load_accepted_scores(folder, source)
    model = report.model_calibration(scores, policy)
    assert model["after"]["n"] == 2
    assert sum(row["count"] for row in model["before"]["bins"]) == 2
    assert sum(row["n"] for row in model["band_subsets"].values()) == 2
    assert provenance["calibration_max_abs_delta"] == 0


@pytest.mark.parametrize("filename,match", [("cnn-v1-seed0.csv", "CSV"), ("cnn-v1-seed0.json", "sidecar")])
def test_tampering_fails_before_analysis(accepted, filename, match):
    folder, source, _ = accepted
    with (folder / filename).open("ab") as handle:
        handle.write(b" ")
    with pytest.raises(ValueError, match=match):
        report.load_accepted_scores(folder, source)


@pytest.mark.parametrize("mutation,match", [("dataset", "FoR test"), ("checks", "checks failed"),
    ("run_id", "identity mismatch"), ("n_clips", "row count"), ("policy", "policy hash")])
def test_rejects_wrong_run_even_with_valid_score_files(accepted, mutation, match):
    folder, source, path = accepted
    metrics = json.loads(path.read_text())
    if mutation == "checks":
        metrics["checks"]["identity"]["passed"] = False
    elif mutation == "policy":
        metrics["inputs"]["risk_policy_sha256"] = "f" * 64
    else:
        metrics["run"][mutation] = {"dataset": "other", "run_id": "d" * 32, "n_clips": 3}[mutation]
    path.write_text(json.dumps(metrics))
    source["metrics_sha256"] = report.sha256(path)
    with pytest.raises(ValueError, match=match):
        report.load_accepted_scores(folder, source)


def test_changed_accepted_report_is_refused(accepted):
    folder, source, path = accepted
    path.write_text(path.read_text() + " ")
    with pytest.raises(ValueError, match="metrics report hash"):
        report.load_accepted_scores(folder, source)


def test_calibration_drift_is_refused(accepted, monkeypatch):
    folder, source, _ = accepted
    from src.risk.calibration import PlattCalibration
    original = PlattCalibration.transform
    monkeypatch.setattr(PlattCalibration, "transform", lambda self, x: original(self, x) + 1e-8)
    with pytest.raises(ValueError, match="frozen calibration"):
        report.load_accepted_scores(folder, source)


def test_plot_export_is_hashable_aggregate_only_and_never_overwrites(accepted, tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    folder, source, _ = accepted
    monkeypatch.setattr(report, "SOURCES", {"v1": source, "v2": source})
    data = report.build_report(v1_scores=folder, v2_scores=folder)
    # Replace only this module's dependency, not global subprocess.check_output:
    # Matplotlib's first font lookup invokes a command and expects bytes.
    monkeypatch.setattr(report, "subprocess", SimpleNamespace(
        check_output=lambda args, **kw: "c" * 40 if "rev-parse" in args else ""))
    out = tmp_path / "report"
    report.write_report(data, out)
    assert json.loads((out / "calibration_report.json").read_text())["H3"]["status"] == "not established"
    for line in (out / "SHA256SUMS.txt").read_text().splitlines():
        digest, filename = line.split("  ")
        assert report.sha256(out / filename) == digest
    for svg in out.glob("*.svg"):
        assert ET.parse(svg).getroot().tag.endswith("svg")
        assert b"\r" not in svg.read_bytes()
        assert all(line == line.rstrip() for line in svg.read_text().splitlines())
    with (out / "reliability_bins.csv").open() as handle:
        rows = list(csv.DictReader(handle))
    assert len(rows) == 40
    assert "a.wav" not in (out / "calibration_report.json").read_text()
    assert b"\r" not in (out / "calibration_report.json").read_bytes()
    with pytest.raises(ValueError, match="already exists"):
        report.write_report(data, out)


def test_dirty_checkout_never_creates_output(accepted, tmp_path, monkeypatch):
    pytest.importorskip("matplotlib")
    monkeypatch.setattr(report, "subprocess", SimpleNamespace(check_output=lambda args, **kw: " M changed"))
    out = tmp_path / "dirty-output"
    with pytest.raises(ValueError, match="clean checkout"):
        report.write_report({}, out)
    assert not out.exists()


def test_committed_aggregate_evidence_hashes_counts_and_ece():
    # Reads only small committed aggregate files, never the saved clip scores.
    evidence = report.REPO / "docs/audit_evidence/stage15_for"
    data = json.loads((evidence / "calibration_report.json").read_text(encoding="utf-8"))
    entries = (evidence / "SHA256SUMS.txt").read_text().splitlines()
    assert len(entries) == 7
    for line in entries:
        digest, name = line.split("  ")
        assert Path(name).name == name
        assert report.sha256(evidence / name) == digest
    assert data["dataset"] == "for"
    assert data["H3"]["status"] == "not established"
    for key, model in data["models"].items():
        assert model["inputs"]["accepted_metrics_sha256"] == report.SOURCES[key]["metrics_sha256"]
        for view in ("before", "after"):
            stats = model[view]
            assert stats["n"] == 2658
            assert stats["n_spoof"] == 1338
            assert stats["n_bonafide"] == 1320
            assert sum(row["count"] for row in stats["bins"]) == stats["n"]
            independent = sum(row["count"] / stats["n"] * abs(row["mean_p"] - row["spoof_frequency"])
                              for row in stats["bins"] if row["count"])
            assert stats["ece"] == pytest.approx(independent, abs=1e-15)
        assert model["deferral_rate"] == model["n_deferred"] / model["after"]["n"]
