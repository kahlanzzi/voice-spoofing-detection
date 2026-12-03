"""Stage 14 claim/score lifecycle tests; synthetic rows only, no dataset access."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

import src.evaluation.stage14_run as run
from src.evaluation.clip_scores import ClipScores
from src.evaluation.run_registry import COMPLETED, STARTED, RunRegistry
from src.evaluation.robustness import CONDITION_IDS, RobustnessError, load_robustness_config


COMMIT = "a" * 40
REPO = Path(__file__).resolve().parents[2]


def _clean(model_kind: str) -> ClipScores:
    baseline = model_kind == run.MODEL_BASELINE
    return ClipScores(
        metadata={
            "evaluation_purpose": "stage11_test",
            "run_id": "b" * 32,
            "model_id": "baseline-v1" if baseline else "cnn-v1-seed0",
            "model_role": run.ROLE_BASELINE if baseline else run.ROLE_BUNDLE,
            "model_artifact_sha256": "c" * 64,
            "manifest_sha256": "d" * 64,
            "n_rows": 2,
            "csv_sha256": "e" * 64,
            "applicable_columns": [],
        },
        clip_id=("FAKE/a.wav", "REAL/b.wav"),
        label=("FAKE", "REAL"),
        group_id=("g1", "g2"),
        raw_score=np.asarray([0.9, 0.1], dtype=np.float64),
        p=None if baseline else np.asarray([0.9, 0.1], dtype=np.float64),
        prediction=("synthetic", "authentic"),
    )


def _context(model_kind: str) -> run.Context:
    baseline = model_kind == run.MODEL_BASELINE
    rows = pd.DataFrame({
        "path": ["FAKE/a.wav", "REAL/b.wav"],
        "label": ["FAKE", "REAL"],
        "group": ["g1", "g2"],
        "subgroup": ["FAKE_other", "REAL"],
    })
    return run.Context(
        commit=COMMIT,
        model_kind=model_kind,
        model_id="baseline-v1" if baseline else "cnn-v1-seed0",
        model_role=run.ROLE_BASELINE if baseline else run.ROLE_BUNDLE,
        artifact_sha256="c" * 64,
        profile=None,
        manifest=None,
        rows=rows,
        clean=_clean(model_kind),
        robustness=load_robustness_config(REPO / "configs" / "robustness.yaml"),
        codec=None,
        checks={"synthetic": {"expected": True, "actual": True, "passed": True}},
        f2_manifest_sha256="d" * 64,
        profile_config_sha256="f" * 64,
        baseline=object() if baseline else None,
        bundle=(SimpleNamespace(bundle=SimpleNamespace(
            policy=SimpleNamespace(threshold=0.5))) if not baseline else None),
        batch_size=None if baseline else 2,
    )


def _approval(tmp_path: Path) -> Path:
    path = tmp_path / "stage14_v1_approval.json"
    path.write_text(json.dumps({
        "schema_version": 1,
        "scope": run.APPROVAL_SCOPE,
        "approved_commit": COMMIT,
        "h6_definition": run.H6_DEFINITION,
        "approvals": {name: f"review:{name.lower()}" for name in run.REQUIRED_APPROVERS},
    }), encoding="utf-8")
    return path


@pytest.fixture
def lifecycle(monkeypatch):
    monkeypatch.setattr(run, "code_version", lambda: {"git_commit": COMMIT})
    monkeypatch.setattr(run, "environment_record", lambda: ({"runtime": "synthetic"}, "x==1\n"))
    monkeypatch.setattr(
        run, "preflight",
        lambda checks, registry_path, model_kind, **_kwargs: _context(model_kind),
    )


def _claim(tmp_path, model_kind: str):
    registry = tmp_path / "registry.jsonl"
    out = tmp_path / model_kind
    record = run.claim(
        registry_path=registry,
        out_dir=out,
        results_ref=f"stage14/{model_kind}/run_report.json",
        approval_record=_approval(tmp_path),
        model_kind=model_kind,
    )
    return registry, out, record


def test_check_is_read_only_and_covers_the_complete_grid(tmp_path, lifecycle):
    registry = tmp_path / "registry.jsonl"
    report = run.check(registry_path=registry, model_kind=run.MODEL_BASELINE)
    assert report["model_id"] == "baseline-v1"
    assert report["conditions"] == list(CONDITION_IDS)
    assert report["counts"] == {
        "label": {"FAKE": 1, "REAL": 1},
        "subgroup": {"FAKE_other": 1, "REAL": 1},
    }
    assert not registry.exists()
    assert list(tmp_path.iterdir()) == []


def test_preflight_forwards_stage11_run_report(tmp_path, monkeypatch):
    report = tmp_path / "stage11-run-report.json"
    observed = {}

    def capture(_checks, **kwargs):
        observed.update(kwargs)
        raise RuntimeError("stopped after argument forwarding")

    monkeypatch.setattr(run, "_base_preflight", capture)
    with pytest.raises(RuntimeError, match="stopped after argument forwarding"):
        run.preflight(
            {}, model_kind=run.MODEL_BASELINE, registry_path=tmp_path / "registry.jsonl",
            clean_scores=tmp_path / "clip_scores", stage11_run_report=report,
            profile_path=tmp_path / "profile.yaml", manifest_path=tmp_path / "manifest.csv",
            robustness_config=tmp_path / "robustness.yaml",
            augmentation_config=tmp_path / "augmentation.yaml",
            colab_runtime_version="2026.10", stage7_evidence=tmp_path / "stage7",
            stage8_evidence=tmp_path / "stage8", stage10_evidence=tmp_path / "stage10",
        )
    assert observed["stage11_run_report"] == report


def test_check_timing_uses_val_a_only_and_writes_nothing(tmp_path, lifecycle, monkeypatch):
    validation_rows = pd.DataFrame({
        "path": ["REAL/val.wav"], "label": ["REAL"], "group": ["vg"],
        "subgroup": ["REAL"],
    })
    monkeypatch.setattr(
        run, "split_rows",
        lambda _manifest, split: validation_rows if split == "val-A" else pytest.fail(split),
    )
    monkeypatch.setattr(
        run, "_condition_features",
        lambda _root, ctx, condition: (
            np.zeros((1, 40), dtype=np.float32),
            {"n_clips": len(ctx.rows), "condition": condition},
        ),
    )
    monkeypatch.setattr(
        run, "_score_condition",
        lambda ctx, _features: (
            np.zeros(len(ctx.rows), dtype=np.float64), None, ("authentic",),
        ),
    )
    clock = iter((10.0, 12.0, 15.0))
    monkeypatch.setattr(run.time, "perf_counter", lambda: next(clock))
    report = run.time_validation_condition(
        root=tmp_path / "val-a", registry_path=tmp_path / "registry.jsonl",
        model_kind=run.MODEL_BASELINE,
    )
    assert report["split"] == "val-A"
    assert report["condition_id"] == run.TIMING_CONDITION
    assert report["feature_seconds"] == 2.0
    assert report["two_pass_score_seconds"] == 3.0
    assert report["estimated_nine_condition_seconds"] == 45.0
    assert list(tmp_path.iterdir()) == []


def test_claims_are_separate_single_model_sets_and_durable(tmp_path, lifecycle):
    registry, baseline_out, baseline = _claim(tmp_path, run.MODEL_BASELINE)
    bundle_out = tmp_path / run.MODEL_BUNDLE
    bundle = run.claim(
        registry_path=registry,
        out_dir=bundle_out,
        results_ref="stage14/cnn_bundle/run_report.json",
        approval_record=_approval(tmp_path),
        model_kind=run.MODEL_BUNDLE,
    )

    records = RunRegistry(registry).records()
    assert [(item.status, item.model_set) for item in records] == [
        (STARTED, ("baseline-v1",)),
        (STARTED, ("cnn-v1-seed0",)),
    ]
    assert baseline["conditions"] == list(CONDITION_IDS)
    assert bundle["conditions"] == list(CONDITION_IDS)
    for out in (baseline_out, bundle_out):
        assert (out / run.CLAIM_JSON).is_file()
        assert (out / run.ENVIRONMENT_JSON).is_file()
        assert (out / run.PIP_FREEZE).is_file()


def test_claim_refuses_a_second_run_for_the_same_model(tmp_path, lifecycle):
    registry, _, first = _claim(tmp_path, run.MODEL_BASELINE)
    with pytest.raises(RobustnessError, match="second run needs a new decision"):
        run.claim(
            registry_path=registry,
            out_dir=tmp_path / "again",
            results_ref="stage14/again/run_report.json",
            approval_record=_approval(tmp_path),
            model_kind=run.MODEL_BASELINE,
        )
    assert len(RunRegistry(registry).records()) == 1
    assert first["run_id"] == RunRegistry(registry).records()[0].run_id


def test_score_writes_all_nine_conditions_and_completes_once(tmp_path, lifecycle, monkeypatch):
    registry, out, claimed = _claim(tmp_path, run.MODEL_BASELINE)

    monkeypatch.setattr(
        run,
        "_condition_features",
        lambda _root, _ctx, condition: (
            np.zeros((2, 40), dtype=np.float32),
            {
                "feature": "mfcc",
                "array_sha256": condition.encode().hex().ljust(64, "0")[:64],
                "features_sha256": "1" * 64,
                "degraded_waveforms_sha256": "2" * 64,
                "n_clips": 2,
            },
        ),
    )
    monkeypatch.setattr(
        run,
        "_score_condition",
        lambda _ctx, _features: (
            np.asarray([0.9, 0.1], dtype=np.float64),
            None,
            ("synthetic", "authentic"),
        ),
    )
    monkeypatch.setattr(
        run,
        "compare_condition",
        lambda _clean, _degraded, *, condition_id, config, forced_binary_threshold: {
            "condition": condition_id,
            "forced_binary_threshold": forced_binary_threshold,
        },
    )

    report = run.score(
        root=tmp_path / "never-read",
        registry_path=registry,
        out_dir=out,
        run_id=claimed["run_id"],
        approval_record=_approval(tmp_path),
        model_kind=run.MODEL_BASELINE,
    )

    assert list(report["conditions"]) == list(CONDITION_IDS)
    assert report["scoring"] == {"device": "cpu", "passes": 2}
    assert (out / run.METRICS_REPORT).is_file()
    assert (out / run.RUN_REPORT).is_file()
    record = RunRegistry(registry).records()[-1]
    assert record.status == COMPLETED
    assert record.run_id == claimed["run_id"]
    with pytest.raises(RobustnessError, match="already started scoring"):
        run.score(
            root=tmp_path,
            registry_path=registry,
            out_dir=out,
            run_id=claimed["run_id"],
            approval_record=_approval(tmp_path),
            model_kind=run.MODEL_BASELINE,
        )


def test_wrong_run_id_is_refused_before_the_once_only_marker(tmp_path, lifecycle):
    registry, out, _ = _claim(tmp_path, run.MODEL_BASELINE)
    with pytest.raises(RobustnessError, match="claim run_id/commit mismatch"):
        run.score(
            root=tmp_path,
            registry_path=registry,
            out_dir=out,
            run_id="f" * 32,
            approval_record=_approval(tmp_path),
            model_kind=run.MODEL_BASELINE,
        )
    assert not (out / run.SCORING_MARKER).exists()


def test_official_approval_binds_commit_h6_and_all_four_reviewers(tmp_path):
    approval = _approval(tmp_path)
    assert run.validate_official_approval(approval, COMMIT)["approved_commit"] == COMMIT

    data = json.loads(approval.read_text(encoding="utf-8"))
    del data["approvals"]["Khalil"]
    approval.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(RobustnessError, match="requires exactly"):
        run.validate_official_approval(approval, COMMIT)
