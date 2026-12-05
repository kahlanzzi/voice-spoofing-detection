"""Read-only Stage 14 v2 preflight; no claim, FoR test audio read, or score command.

This binds the frozen F5 bundle seed to its completed Stage 11 v2 clean scores before
the Stage 14 v2 claim/score procedure is proposed for review (D41, D48 (8), D50 (3)).
"""
from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

from src.augmentation.codec import FFmpegCodecBackend
from src.augmentation.config import load_augmentation_config
from src.augmentation.selection_set_build import official_runtime_record
from src.bundle.f5 import verify as verify_f5
from src.bundle.model_loader import load_bundle_model
from src.evaluation.robustness import CONDITION_IDS, RobustnessError, load_robustness_config
from src.evaluation.run_registry import RunRegistry
from src.evaluation.stage11_run import _counts, environment_gate, split_rows
from src.evaluation.stage11_v2_run import ROLE_BUNDLE, model_ids_v2
from src.evaluation.stage14_run import (
    DATASET, PURPOSE, SPLIT, _check, _check_clean_rows, _record,
    read_stage11_clean_scores,
)
from src.preprocessing.profile import load_profile
from src.preprocessing.validation import (
    F2_MANIFEST_SHA256, code_version, load_f2_manifest, sha256_file,
)


ROOT = Path(__file__).resolve().parents[2]
F5_RECORD = ROOT / "docs/audit_evidence/v2_bundle/f5_record.json"
STAGE11_V2_REPORT = ROOT / "docs/audit_evidence/stage11_v2_run/run_report.json"


def check(*, registry_path, clean_scores, stage11_run_report, profile_path,
          manifest_path, robustness_config, augmentation_config, colab_runtime_version,
          f5_bundle, f5_record, expected_started_run_id=None) -> dict:
    """Verify identities and pins using metadata and the bundle only; write nothing."""
    checks = {}
    commit = code_version()["git_commit"]
    if re.fullmatch(r"[0-9a-f]{40}", commit) is None:
        raise RobustnessError(f"code commit must be a full lowercase SHA-1, got {commit!r}")
    _record(checks, "code_commit", commit)
    environment_gate(checks)

    profile_path, manifest_path = Path(profile_path), Path(manifest_path)
    profile = load_profile(profile_path)
    robust = load_robustness_config(robustness_config)
    _check(checks, "sample_rate", profile.sample_rate, robust.sample_rate)
    _check(checks, "f2_manifest_sha256", F2_MANIFEST_SHA256, sha256_file(manifest_path))
    rows = split_rows(load_f2_manifest(manifest_path), SPLIT)  # metadata only

    augmentation = load_augmentation_config(Path(augmentation_config))
    if not augmentation.ffmpeg_pin_complete:
        raise RobustnessError("FFmpeg pin is incomplete")
    codec = FFmpegCodecBackend(augmentation.ffmpeg, robust.sample_rate)
    codec.verify_pin()
    _record(checks, "official_runtime", official_runtime_record(codec, colab_runtime_version))

    _check(checks, "f5.record_sha256", sha256_file(F5_RECORD), sha256_file(Path(f5_record)))
    _check(checks, "stage11_v2.report_sha256", sha256_file(STAGE11_V2_REPORT),
           sha256_file(Path(stage11_run_report)))
    verification = verify_f5(f5_bundle, f5_record)
    bundle = load_bundle_model(f5_bundle)
    record = json.loads(Path(f5_record).read_text(encoding="utf-8"))
    architecture, seed = record["architecture"], record["bundle_seed"]
    model_id = f"{architecture}-v2-seed{seed}"
    _check(checks, "f5.manifest_sha256", record["manifest_sha256"],
           verification["manifest_sha256"])
    _check(checks, "f5.architecture", architecture, bundle.architecture)
    _check(checks, "f5.bundle_seed", seed, bundle.metadata.get("seed"))
    _check(checks, "f5.profile_sha256", record["components"]["profile"]["sha256"],
           sha256_file(profile_path))
    _check(checks, "f5.profile_fingerprint", record["components"]["profile"]["fingerprint"],
           profile.fingerprint())

    model_set = tuple(sorted(model_ids_v2(architecture)))
    clean = read_stage11_clean_scores(
        clean_scores, model_id=model_id, registry_path=registry_path,
        manifest_path=manifest_path, run_report_path=stage11_run_report,
        expected_model_set=model_set, expected_roles=(ROLE_BUNDLE,))
    _check(checks, "clean.model_role", ROLE_BUNDLE, clean.metadata["model_role"])
    _check(checks, "clean.model_artifact_sha256", bundle.bundle.checkpoint_sha256,
           clean.metadata["model_artifact_sha256"])
    _check(checks, "f5.stage11_v2_run_id", record["stage11_v2"]["run_id"],
           clean.metadata["run_id"])
    _check_clean_rows(clean, rows)

    earlier = [r for r in RunRegistry(registry_path).records()
               if (r.dataset, r.split, r.evaluation_purpose, r.model_set)
               == (DATASET, SPLIT, PURPOSE, (model_id,))]
    if expected_started_run_id is None and earlier:
        raise RobustnessError(
            f"Stage 14 v2 already has a {earlier[0].status} claim for {model_id}; "
            "do not start another run")
    if expected_started_run_id is not None and (
        len(earlier) != 1 or earlier[0].run_id != expected_started_run_id
        or earlier[0].status != "started" or earlier[0].code_commit != commit
    ):
        raise RobustnessError("registry does not hold exactly the matching started Stage 14 v2 claim")
    return {
        "schema_version": 1,
        "code_commit": commit,
        "dataset": DATASET,
        "split": SPLIT,
        "evaluation_purpose": PURPOSE,
        "model_id": model_id,
        "model_role": ROLE_BUNDLE,
        "model_artifact_sha256": bundle.bundle.checkpoint_sha256,
        "conditions": list(CONDITION_IDS),
        "counts": _counts(rows),
        "clean_scores": {
            "run_id": clean.metadata["run_id"],
            "csv_sha256": clean.metadata["csv_sha256"],
        },
        "checks": checks,
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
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
    args = parser.parse_args(argv)
    result = check(
        registry_path=args.registry, clean_scores=args.clean_scores,
        stage11_run_report=args.stage11_run_report, profile_path=args.profile,
        manifest_path=args.manifest, robustness_config=args.robustness_config,
        augmentation_config=args.augmentation_config,
        colab_runtime_version=args.colab_runtime_version,
        f5_bundle=args.f5_bundle, f5_record=args.f5_record)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
