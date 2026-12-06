"""Guarded, once-only Stage 14 v2 FoR robustness claim and scoring lifecycle.

No command accepts a dataset or split. The read-only v2 check is the first gate.
The claim never reads test audio; score consumes only its matching started claim.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import re
from datetime import datetime, timezone
from pathlib import Path

import numpy as np

from src.augmentation.codec import FFmpegCodecBackend
from src.augmentation.config import load_augmentation_config
from src.bundle.model_loader import load_bundle_model
from src.evaluation.clip_scores import read_clip_scores, write_clip_scores
from src.evaluation.robustness import CONDITION_IDS, RobustnessError, compare_condition, load_robustness_config
from src.evaluation.run_registry import STARTED, RunRegistry
from src.evaluation.stage11_run import (
    CLAIM_JSON, DEVICE, ENVIRONMENT_JSON, ENVIRONMENT_SCORE_JSON, PIP_FREEZE,
    SCORING_MARKER, _check_results_ref, _create, _json_text, bundle_outputs,
    environment_record, split_rows,
)
from src.evaluation.stage11_v2_run import ROLE_BUNDLE, load_v2_evidence
from src.evaluation.stage14_run import (
    CLIP_SCORES_DIR, CONDITIONS_DIR, DATASET, METRICS_REPORT, PURPOSE,
    RUN_REPORT, SPLIT, _condition_features, _read_claim, read_stage11_clean_scores,
)
from src.evaluation.stage11_v2_run import model_ids_v2
from src.evaluation.stage14_v2_check import check
from src.models.v2_checkpoint import INPUTS
from src.preprocessing.profile import load_profile
from src.preprocessing.validation import code_version, load_f2_manifest, sha256_file
from src.training.v2_config import load_v2_config
from src.tuning.v2_risk_run import model_inputs, score_clips


APPROVAL_SCOPE = "stage14_v2_official"
H9_DEFINITION = "paired_white_gaussian_noise_10db_eer_v1_minus_v2"
REQUIRED_APPROVERS = frozenset({"Donia", "Iheb", "Khalil", "Malak"})
_RUN_ID = re.compile(r"[0-9a-f]{32}")


def validate_official_approval(path, commit: str) -> dict:
    """Require actual four-person references for the exact reviewed commit."""
    try:
        record = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError) as error:
        raise RobustnessError(f"cannot read Stage 14 v2 approval record: {error}") from None
    keys = {"schema_version", "scope", "approved_commit", "h9_definition", "approvals"}
    if not isinstance(record, dict) or set(record) != keys:
        raise RobustnessError(f"Stage 14 v2 approval keys must be exactly {sorted(keys)}")
    if (record["schema_version"], record["scope"], record["approved_commit"],
            record["h9_definition"]) != (1, APPROVAL_SCOPE, commit, H9_DEFINITION):
        raise RobustnessError("Stage 14 v2 approval does not bind this commit and H9 definition")
    approvals = record["approvals"]
    if not isinstance(approvals, dict) or set(approvals) != REQUIRED_APPROVERS:
        raise RobustnessError("Stage 14 v2 requires four named approvals")
    if any(not isinstance(value, str) or not value.strip()
           or value.strip().lower() in {"todo", "pending", "placeholder", "tbd"}
           for value in approvals.values()):
        raise RobustnessError("each Stage 14 v2 approval needs a real evidence reference")
    return record


def _inputs(args) -> dict:
    return {
        "clean_scores": args.clean_scores,
        "stage11_run_report": args.stage11_run_report,
        "profile_path": args.profile,
        "manifest_path": args.manifest,
        "robustness_config": args.robustness_config,
        "augmentation_config": args.augmentation_config,
        "colab_runtime_version": args.colab_runtime_version,
        "f5_bundle": args.f5_bundle,
        "f5_record": args.f5_record,
    }


def _scoring_context(inputs: dict, gate: dict, v2_config):
    bundle = load_bundle_model(inputs["f5_bundle"])
    if bundle.architecture != "crnn" or INPUTS[bundle.architecture] != "logmel":
        raise RobustnessError("Stage 14 v2 requires the frozen F5 CRNN log-Mel bundle")
    evidence = load_v2_evidence()
    if evidence.winner != bundle.architecture:
        raise RobustnessError("F5 architecture differs from the approved v2 winner")
    batch_size = load_v2_config(v2_config).require_batch_sizes()[bundle.architecture]
    if batch_size != evidence.batch_size:
        raise RobustnessError("Stage 14 v2 batch size differs from frozen v2 risk evidence")
    profile = load_profile(inputs["profile_path"])
    robustness = load_robustness_config(inputs["robustness_config"])
    augmentation = load_augmentation_config(Path(inputs["augmentation_config"]))
    codec = FFmpegCodecBackend(augmentation.ffmpeg, robustness.sample_rate)
    codec.verify_pin()
    rows = split_rows(load_f2_manifest(inputs["manifest_path"]), SPLIT)
    clean = read_stage11_clean_scores(
        inputs["clean_scores"], model_id=gate["model_id"],
        registry_path=inputs["registry_path"],
        manifest_path=inputs["manifest_path"],
        run_report_path=inputs["stage11_run_report"],
        expected_model_set=tuple(sorted(model_ids_v2(bundle.architecture))),
        expected_roles=(ROLE_BUNDLE,))
    from types import SimpleNamespace
    context = SimpleNamespace(
        rows=rows, model_kind="v2_bundle", robustness=robustness,
        profile=profile, codec=codec)
    return bundle, batch_size, rows, clean, context


def claim(*, registry_path, out_dir, results_ref, approval_record, v2_config, **inputs) -> dict:
    """Check without test audio, then append one started registry record."""
    results_ref = _check_results_ref(results_ref)
    out_dir = Path(out_dir)
    if out_dir.exists():
        raise RobustnessError(f"output folder already exists: {out_dir}")
    gate = check(registry_path=registry_path, **inputs)
    _scoring_context({**inputs, "registry_path": registry_path},
                     gate, v2_config)  # no test audio
    approval = validate_official_approval(approval_record, gate["code_commit"])
    environment, freeze = environment_record()
    registry = RunRegistry(registry_path)
    run_id = registry.claim(DATASET, SPLIT, (gate["model_id"],),
                            gate["code_commit"], evaluation_purpose=PURPOSE)
    last = RunRegistry(registry_path).records()[-1]
    if (last.run_id, last.status, last.code_commit) != (
            run_id, STARTED, gate["code_commit"]):
        raise RobustnessError("registry did not durably record this Stage 14 v2 claim")
    out_dir.mkdir(parents=True)
    environment_bytes = _json_text(environment).encode("utf-8")
    freeze_bytes = freeze.encode("utf-8")
    _create(out_dir / ENVIRONMENT_JSON, environment_bytes)
    _create(out_dir / PIP_FREEZE, freeze_bytes)
    record = {
        "schema_version": 1, "run_id": run_id,
        "code_commit": gate["code_commit"],
        "registry_sha256": sha256_file(Path(registry_path)),
        "results_ref": results_ref,
        "dataset": DATASET, "split": SPLIT, "evaluation_purpose": PURPOSE,
        "model_kind": "v2_bundle", "model_id": gate["model_id"],
        "model_role": ROLE_BUNDLE,
        "model_artifact_sha256": gate["model_artifact_sha256"],
        "conditions": list(CONDITION_IDS),
        "pre_claim_checks": gate["checks"],
        "clean_scores": gate["clean_scores"],
        "environment_files": {
            ENVIRONMENT_JSON: hashlib.sha256(environment_bytes).hexdigest(),
            PIP_FREEZE: hashlib.sha256(freeze_bytes).hexdigest()},
        "counts": gate["counts"],
        "official_approval_sha256": sha256_file(Path(approval_record)),
        "official_approval": approval,
    }
    _create(out_dir / CLAIM_JSON, _json_text(record).encode("utf-8"))
    return record


def _score_twice(bundle, features, batch_size: int, n_rows: int) -> np.ndarray:
    tensor = model_inputs("logmel", features, bundle.mean, bundle.std)
    first = score_clips(bundle.model, tensor, batch_size)
    second = score_clips(bundle.model, tensor, batch_size)
    if first.dtype != np.float64 or first.shape != (n_rows,) or first.tobytes() != second.tobytes():
        raise RobustnessError("Stage 14 v2 scores differ between two CPU passes")
    return first


def score(*, root, registry_path, out_dir, run_id, approval_record, v2_config, **inputs) -> dict:
    """Consume one durable claim and score all nine conditions exactly once."""
    if not isinstance(run_id, str) or _RUN_ID.fullmatch(run_id) is None:
        raise RobustnessError("run_id must be 32 lowercase hexadecimal characters")
    out_dir = Path(out_dir)
    claim_path = out_dir / CLAIM_JSON
    if not claim_path.is_file():
        raise RobustnessError(f"missing durable claim: {claim_path}")
    commit = code_version()["git_commit"]
    claimed = json.loads(claim_path.read_text(encoding="utf-8"))
    if (claimed.get("run_id"), claimed.get("code_commit")) != (run_id, commit):
        raise RobustnessError("claim run ID or commit differs from this scoring session")
    approval = validate_official_approval(approval_record, commit)
    if (claimed.get("official_approval_sha256") != sha256_file(Path(approval_record))
            or claimed.get("official_approval") != approval):
        raise RobustnessError("approval record changed since the claim")
    gate = check(registry_path=registry_path, expected_started_run_id=run_id, **inputs)
    claim_record, claim_sha = _read_claim(out_dir, run_id, commit, registry_path)
    if (claim_record.get("model_id"), claim_record.get("model_artifact_sha256"),
            claim_record.get("conditions"), claim_record.get("clean_scores"),
            claim_record.get("counts")) != (
            gate["model_id"], gate["model_artifact_sha256"],
            gate["conditions"], gate["clean_scores"], gate["counts"]):
        raise RobustnessError("Stage 14 v2 inputs differ from the saved claim")
    bundle, batch_size, rows, clean, context = _scoring_context(
        {**inputs, "registry_path": registry_path}, gate, v2_config)
    if hasattr(bundle.model, "to"):
        bundle.model.to("cpu")
    marker = {"run_id": run_id, "timestamp": datetime.now(timezone.utc).isoformat(timespec="seconds")}
    try:
        _create(out_dir / SCORING_MARKER, _json_text(marker).encode("utf-8"))
    except ValueError:
        raise RobustnessError("scoring already started; a retry requires a new team decision") from None
    score_environment = _json_text(environment_record()[0]).encode("utf-8")
    _create(out_dir / ENVIRONMENT_SCORE_JSON, score_environment)

    condition_root = out_dir / CONDITIONS_DIR
    condition_root.mkdir()
    columns = {
        "clip_id": rows["path"].tolist(), "label": rows["label"].tolist(),
        "group_id": rows["group"].tolist()}
    condition_records, metrics = {}, {}
    for condition_id in CONDITION_IDS:
        features, feature_record = _condition_features(root, context, condition_id)
        raw = _score_twice(bundle, features, batch_size, len(rows))
        p, prediction = bundle_outputs(bundle.bundle.policy, raw)
        folder = condition_root / condition_id / CLIP_SCORES_DIR
        folder.mkdir(parents=True)
        csv_path, sidecar_path = write_clip_scores(
            folder, evaluation_purpose=PURPOSE, run_id=run_id,
            model_id=gate["model_id"], model_role=ROLE_BUNDLE,
            model_artifact_sha256=gate["model_artifact_sha256"],
            manifest_sha256=sha256_file(Path(inputs["manifest_path"])),
            raw_score=raw, p=p, prediction=prediction, **columns)
        degraded = read_clip_scores(folder, gate["model_id"])
        metrics[condition_id] = compare_condition(
            clean, degraded, condition_id=condition_id,
            config=context.robustness,
            forced_binary_threshold=float(bundle.bundle.policy.threshold))
        condition_records[condition_id] = {
            "features": feature_record,
            "csv_sha256": sha256_file(csv_path),
            "sidecar_sha256": sha256_file(sidecar_path),
            "n_rows": len(rows)}
    metrics_payload = {
        "schema_version": 1, "run_id": run_id,
        "model_id": gate["model_id"], "conditions": metrics}
    _create(out_dir / METRICS_REPORT, _json_text(metrics_payload).encode("utf-8"))
    report = {
        "schema_version": 1, "run_id": run_id, "code_commit": commit,
        "dataset": DATASET, "split": SPLIT, "evaluation_purpose": PURPOSE,
        "model_kind": "v2_bundle", "model_id": gate["model_id"],
        "model_role": ROLE_BUNDLE,
        "model_artifact_sha256": gate["model_artifact_sha256"],
        "claim_sha256": claim_sha,
        "scoring_marker_sha256": sha256_file(out_dir / SCORING_MARKER),
        "pre_scoring_checks": gate["checks"],
        "environment_files": claim_record["environment_files"],
        "environment_score_sha256": hashlib.sha256(score_environment).hexdigest(),
        "environment_same_as_claim": score_environment == (out_dir / ENVIRONMENT_JSON).read_bytes(),
        "scoring": {"device": DEVICE, "passes": 2},
        "clean_scores": claim_record["clean_scores"],
        "conditions": condition_records,
        "metrics_report_sha256": sha256_file(out_dir / METRICS_REPORT),
        "counts": claim_record["counts"],
    }
    _create(out_dir / RUN_REPORT, _json_text(report).encode("utf-8"))
    RunRegistry(registry_path).complete(run_id, results_ref=claim_record["results_ref"])
    return report


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("check", "claim", "score"):
        command = commands.add_parser(name)
        command.add_argument("--registry", type=Path, required=True)
        command.add_argument("--clean-scores", type=Path, required=True)
        command.add_argument("--stage11-run-report", type=Path, required=True)
        command.add_argument("--profile", type=Path, required=True)
        command.add_argument("--manifest", type=Path, required=True)
        command.add_argument("--robustness-config", type=Path, default=Path("configs/robustness.yaml"))
        command.add_argument("--augmentation-config", type=Path, default=Path("configs/augmentation.yaml"))
        command.add_argument("--colab-runtime-version", required=True)
        command.add_argument("--f5-bundle", type=Path, required=True)
        command.add_argument("--f5-record", type=Path, required=True)
        if name != "check":
            command.add_argument("--v2-config", type=Path, default=Path("configs/v2_candidates.yaml"))
            command.add_argument("--out", type=Path, required=True)
            command.add_argument("--approval-record", type=Path, required=True)
        if name == "claim":
            command.add_argument("--results-ref", required=True)
        if name == "score":
            command.add_argument("--root", type=Path, required=True)
            command.add_argument("--run-id", required=True)
    args = parser.parse_args(argv)
    inputs = _inputs(args)
    if args.command == "check":
        result = check(registry_path=args.registry, **inputs)
    elif args.command == "claim":
        result = claim(registry_path=args.registry, out_dir=args.out,
                       results_ref=args.results_ref, approval_record=args.approval_record,
                       v2_config=args.v2_config, **inputs)
    else:
        result = score(root=args.root, registry_path=args.registry, out_dir=args.out,
                       run_id=args.run_id, approval_record=args.approval_record,
                       v2_config=args.v2_config, **inputs)
    print(_json_text(result), end="")


if __name__ == "__main__":
    main()
