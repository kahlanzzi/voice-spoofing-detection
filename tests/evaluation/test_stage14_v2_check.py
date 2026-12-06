"""Stage 14 v2 preflight uses synthetic metadata only; no test audio or model scoring."""
from __future__ import annotations

import json
from pathlib import Path
from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from tests._torch import require_torch

torch = require_torch()

import src.evaluation.stage14_v2_check as v2
from src.evaluation.clip_scores import ClipScores
from src.evaluation.robustness import RobustnessError
from src.evaluation.run_registry import RunRegistry


def test_check_binds_f5_and_v2_clean_scores_and_refuses_prior_claim(tmp_path, monkeypatch):
    record = json.loads(v2.F5_RECORD.read_text(encoding="utf-8"))
    model_id = "crnn-v2-seed1"
    artifact = record["components"]["checkpoint"]["sha256"]
    rows = pd.DataFrame({
        "path": ["REAL/synthetic.wav"], "label": ["REAL"],
        "group": ["g1"], "subgroup": ["REAL"],
    })
    clean = ClipScores(
        metadata={
            "model_role": "v2_bundle_seed", "model_artifact_sha256": artifact,
            "run_id": record["stage11_v2"]["run_id"], "csv_sha256": "e" * 64,
        },
        clip_id=("REAL/synthetic.wav",), label=("REAL",), group_id=("g1",),
        raw_score=np.array([0.1], dtype=np.float64),
        p=np.array([0.2], dtype=np.float64), prediction=("authentic",),
    )
    observed = {}

    class Codec:
        def __init__(self, *_args):
            pass

        def verify_pin(self):
            pass

    monkeypatch.setattr(v2, "code_version", lambda: {"git_commit": "a" * 40})
    monkeypatch.setattr(v2, "environment_gate", lambda _checks: None)
    monkeypatch.setattr(v2, "load_profile", lambda _path: SimpleNamespace(
        sample_rate=16000, fingerprint=lambda: record["components"]["profile"]["fingerprint"]))
    monkeypatch.setattr(v2, "load_robustness_config", lambda _path: SimpleNamespace(sample_rate=16000))
    monkeypatch.setattr(v2, "load_f2_manifest", lambda _path: object())
    monkeypatch.setattr(v2, "split_rows", lambda _manifest, split: rows if split == "test" else None)
    monkeypatch.setattr(v2, "load_augmentation_config", lambda _path: SimpleNamespace(
        ffmpeg_pin_complete=True, ffmpeg={}))
    monkeypatch.setattr(v2, "FFmpegCodecBackend", Codec)
    monkeypatch.setattr(v2, "official_runtime_record", lambda *_args: {"gpu": "T4"})
    monkeypatch.setattr(v2, "verify_f5", lambda *_args: {
        "manifest_sha256": record["manifest_sha256"]})
    monkeypatch.setattr(v2, "load_bundle_model", lambda _path: SimpleNamespace(
        architecture="crnn", metadata={"seed": 1},
        bundle=SimpleNamespace(checkpoint_sha256=artifact)))

    def read_clean(*_args, **kwargs):
        observed.update(kwargs)
        return clean

    monkeypatch.setattr(v2, "read_stage11_clean_scores", read_clean)
    registry = tmp_path / "registry.jsonl"
    kwargs = dict(
        registry_path=registry, clean_scores=tmp_path / "clean",
        stage11_run_report=v2.STAGE11_V2_REPORT,
        profile_path=tmp_path / "profile.yaml", manifest_path=tmp_path / "manifest.csv",
        robustness_config=tmp_path / "robustness.yaml",
        augmentation_config=tmp_path / "augmentation.yaml",
        colab_runtime_version="2026.10", f5_bundle=tmp_path / "f5", f5_record=v2.F5_RECORD,
    )
    monkeypatch.setattr(v2, "F2_MANIFEST_SHA256", "f" * 64)
    monkeypatch.setattr(v2, "sha256_file", lambda path: (
        "f" * 64 if Path(path) == kwargs["manifest_path"] else
        record["components"]["profile"]["sha256"] if Path(path) == kwargs["profile_path"] else
        "same" if Path(path) in {v2.F5_RECORD, v2.STAGE11_V2_REPORT} else "unexpected"))

    result = v2.check(**kwargs)
    assert result["model_id"] == model_id
    assert result["model_role"] == "v2_bundle_seed"
    assert len(result["conditions"]) == 9
    assert observed["expected_model_set"] == tuple(f"crnn-v2-seed{i}" for i in range(3))
    assert observed["expected_roles"] == ("v2_bundle_seed",)
    assert not registry.exists()

    run_id = RunRegistry(registry).claim("for", "test", (model_id,), "a" * 40,
                                         evaluation_purpose="stage14_robustness")
    with pytest.raises(RobustnessError, match="already has a started claim"):
        v2.check(**kwargs)
    assert v2.check(**kwargs, expected_started_run_id=run_id)["model_id"] == model_id
    with pytest.raises(RobustnessError, match="matching started"):
        v2.check(**kwargs, expected_started_run_id="f" * 32)
    RunRegistry(registry).complete(run_id, results_ref="stage14/v2/run_report.json")
    with pytest.raises(RobustnessError, match="matching started"):
        v2.check(**kwargs, expected_started_run_id=run_id)
