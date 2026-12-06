"""The v2 timing gate reads val-A only and never claims a registry key."""
from __future__ import annotations

from types import SimpleNamespace

import numpy as np
import pandas as pd
import pytest

from tests._torch import require_torch

torch = require_torch()

import src.evaluation.stage14_v2_timing as timing
from src.evaluation.robustness import RobustnessError


def test_timing_uses_only_val_a_after_check_and_scores_twice(tmp_path, monkeypatch):
    rows = pd.DataFrame({"path": ["REAL/val-a.wav"], "label": ["REAL"], "group": ["g1"]})
    observed = []
    registry = tmp_path / "registry.jsonl"

    def checked(**kwargs):
        observed.append(("check", kwargs["registry_path"]))
        return {"code_commit": "a" * 40, "model_id": "crnn-v2-seed1"}

    def select(_manifest, split):
        observed.append(("split", split))
        assert split == "val-A"
        return rows

    def features(_root, ctx, condition):
        observed.append(("features", tuple(ctx.rows["path"]), condition))
        return np.zeros((1, 1, 64, 197), dtype=np.float32), {"n_clips": 1}

    def score(_model, _tensor, batch_size):
        observed.append(("score", batch_size))
        return np.array([0.5], dtype=np.float64)

    class Codec:
        def __init__(self, *_args):
            pass

        def verify_pin(self):
            pass

    monkeypatch.setattr(timing, "check", checked)
    monkeypatch.setattr(timing, "load_bundle_model", lambda _p: SimpleNamespace(
        architecture="crnn", mean=None, std=None, model=object()))
    monkeypatch.setattr(timing, "load_profile", lambda _p: object())
    monkeypatch.setattr(timing, "load_robustness_config", lambda _p: SimpleNamespace(sample_rate=16000))
    monkeypatch.setattr(timing, "load_augmentation_config", lambda _p: SimpleNamespace(ffmpeg={}))
    monkeypatch.setattr(timing, "FFmpegCodecBackend", Codec)
    monkeypatch.setattr(timing, "load_f2_manifest", lambda _p: object())
    monkeypatch.setattr(timing, "split_rows", select)
    monkeypatch.setattr(timing, "load_v2_evidence", lambda: SimpleNamespace(winner="crnn", batch_size=256))
    monkeypatch.setattr(timing, "load_v2_config", lambda _p: SimpleNamespace(
        require_batch_sizes=lambda: {"crnn": 256}))
    monkeypatch.setattr(timing, "_condition_features", features)
    monkeypatch.setattr(timing, "model_inputs", lambda *_args: object())
    monkeypatch.setattr(timing, "score_clips", score)

    kwargs = dict(root=tmp_path / "audio", registry_path=registry, clean_scores=tmp_path / "clean",
                  stage11_run_report=tmp_path / "stage11.json", profile_path=tmp_path / "profile.yaml",
                  manifest_path=tmp_path / "manifest.csv", robustness_config=tmp_path / "robust.yaml",
                  augmentation_config=tmp_path / "augmentation.yaml", colab_runtime_version="2026.10",
                  f5_bundle=tmp_path / "f5", f5_record=tmp_path / "f5.json",
                  v2_config=tmp_path / "v2.yaml")
    result = timing.time_validation_condition(**kwargs)
    assert result["split"] == "val-A"
    assert result["n_rows"] == 1
    assert result["estimated_nine_condition_seconds"] == pytest.approx(
        result["condition_total_seconds"] * 9)
    assert observed == [
        ("check", registry), ("split", "val-A"),
        ("features", ("REAL/val-a.wav",), timing.TIMING_CONDITION),
        ("score", 256), ("score", 256)]
    assert not registry.exists()

    monkeypatch.setattr(timing, "score_clips", lambda *_args: np.array([0.5], dtype=np.float32))
    with pytest.raises(RobustnessError, match="two CPU passes"):
        timing.time_validation_condition(**kwargs)
    assert not registry.exists()


def test_timing_refuses_unreviewed_batch_size(tmp_path, monkeypatch):
    monkeypatch.setattr(timing, "check", lambda **_kwargs: {"code_commit": "a" * 40,
                                                             "model_id": "crnn-v2-seed1"})
    monkeypatch.setattr(timing, "load_bundle_model", lambda _p: SimpleNamespace(architecture="crnn"))
    monkeypatch.setattr(timing, "load_profile", lambda _p: object())
    monkeypatch.setattr(timing, "load_robustness_config", lambda _p: SimpleNamespace(sample_rate=16000))
    monkeypatch.setattr(timing, "load_augmentation_config", lambda _p: SimpleNamespace(ffmpeg={}))
    monkeypatch.setattr(timing, "FFmpegCodecBackend", lambda *_args: SimpleNamespace(verify_pin=lambda: None))
    monkeypatch.setattr(timing, "load_f2_manifest", lambda _p: object())
    monkeypatch.setattr(timing, "split_rows", lambda *_args: pd.DataFrame())
    monkeypatch.setattr(timing, "load_v2_evidence", lambda: SimpleNamespace(winner="crnn", batch_size=256))
    monkeypatch.setattr(timing, "load_v2_config", lambda _p: SimpleNamespace(
        require_batch_sizes=lambda: {"crnn": 32}))
    with pytest.raises(RobustnessError, match="batch size differs"):
        timing.time_validation_condition(
            root=tmp_path, registry_path=tmp_path / "registry", clean_scores=tmp_path,
            stage11_run_report=tmp_path, profile_path=tmp_path, manifest_path=tmp_path,
            robustness_config=tmp_path, augmentation_config=tmp_path,
            colab_runtime_version="2026.10", f5_bundle=tmp_path,
            f5_record=tmp_path, v2_config=tmp_path)
