"""Time one Stage 14 v2 condition on FoR val-A; never read test audio or claim a run."""
from __future__ import annotations

import argparse
import json
import time
from pathlib import Path
from types import SimpleNamespace

import numpy as np

from src.augmentation.codec import FFmpegCodecBackend
from src.augmentation.config import load_augmentation_config
from src.bundle.model_loader import load_bundle_model
from src.evaluation.robustness import CONDITION_IDS, RobustnessError, load_robustness_config
from src.evaluation.stage11_run import split_rows
from src.evaluation.stage11_v2_run import load_v2_evidence
from src.evaluation.stage14_run import TIMING_CONDITION, _condition_features
from src.evaluation.stage14_v2_check import check
from src.models.v2_checkpoint import INPUTS
from src.preprocessing.profile import load_profile
from src.preprocessing.validation import load_f2_manifest
from src.tuning.v2_risk_run import model_inputs, score_clips
from src.training.v2_config import load_v2_config


def time_validation_condition(*, root, registry_path, clean_scores, stage11_run_report,
                              profile_path, manifest_path, robustness_config,
                              augmentation_config, colab_runtime_version, f5_bundle,
                              f5_record, v2_config) -> dict:
    """Pass the full v2 gate, then process only F2 val-A rows in memory."""
    gate = check(
        registry_path=registry_path, clean_scores=clean_scores,
        stage11_run_report=stage11_run_report, profile_path=profile_path,
        manifest_path=manifest_path, robustness_config=robustness_config,
        augmentation_config=augmentation_config,
        colab_runtime_version=colab_runtime_version, f5_bundle=f5_bundle,
        f5_record=f5_record)
    bundle = load_bundle_model(f5_bundle)
    if bundle.architecture != "crnn" or INPUTS[bundle.architecture] != "logmel":
        raise RobustnessError("the frozen F5 timing path requires the CRNN log-Mel bundle")
    profile = load_profile(profile_path)
    robustness = load_robustness_config(robustness_config)
    augmentation = load_augmentation_config(Path(augmentation_config))
    codec = FFmpegCodecBackend(augmentation.ffmpeg, robustness.sample_rate)
    codec.verify_pin()
    rows = split_rows(load_f2_manifest(manifest_path), "val-A")
    evidence = load_v2_evidence()
    if evidence.winner != bundle.architecture:
        raise RobustnessError("v2 risk winner differs from the F5 architecture")
    batch_size = load_v2_config(v2_config).require_batch_sizes()[bundle.architecture]
    if batch_size != evidence.batch_size:
        raise RobustnessError("v2 timing batch size differs from the frozen risk run")
    context = SimpleNamespace(
        rows=rows, model_kind="v2_bundle", robustness=robustness,
        profile=profile, codec=codec)

    start = time.perf_counter()
    features, feature_record = _condition_features(root, context, TIMING_CONDITION)
    after_features = time.perf_counter()
    tensor = model_inputs("logmel", features, bundle.mean, bundle.std)
    first = score_clips(bundle.model, tensor, batch_size)
    second = score_clips(bundle.model, tensor, batch_size)
    after_scores = time.perf_counter()
    if (first.dtype != np.float64 or first.shape != (len(rows),)
            or first.tobytes() != second.tobytes()):
        raise RobustnessError("v2 timing scores changed between two CPU passes")
    return {
        "schema_version": 1,
        "code_commit": gate["code_commit"],
        "dataset": "for",
        "split": "val-A",
        "evaluation_purpose": "stage14_check_timing",
        "model_id": gate["model_id"],
        "condition_id": TIMING_CONDITION,
        "n_rows": len(rows),
        "feature_record": feature_record,
        "feature_seconds": after_features - start,
        "two_pass_score_seconds": after_scores - after_features,
        "condition_total_seconds": after_scores - start,
        "estimated_nine_condition_seconds": (after_scores - start) * len(CONDITION_IDS),
    }


def main(argv: list[str] | None = None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--root", type=Path, required=True, help="extracted FoR root; only val-A rows are read")
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--clean-scores", type=Path, required=True)
    parser.add_argument("--stage11-run-report", type=Path, required=True)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--manifest", type=Path, required=True)
    parser.add_argument("--robustness-config", type=Path, default=Path("configs/robustness.yaml"))
    parser.add_argument("--augmentation-config", type=Path, default=Path("configs/augmentation.yaml"))
    parser.add_argument("--colab-runtime-version", required=True)
    parser.add_argument("--f5-bundle", type=Path, required=True)
    parser.add_argument("--f5-record", type=Path, required=True)
    parser.add_argument("--v2-config", type=Path, default=Path("configs/v2_candidates.yaml"))
    args = parser.parse_args(argv)
    result = time_validation_condition(
        root=args.root, registry_path=args.registry, clean_scores=args.clean_scores,
        stage11_run_report=args.stage11_run_report, profile_path=args.profile,
        manifest_path=args.manifest, robustness_config=args.robustness_config,
        augmentation_config=args.augmentation_config,
        colab_runtime_version=args.colab_runtime_version,
        f5_bundle=args.f5_bundle, f5_record=args.f5_record, v2_config=args.v2_config)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
