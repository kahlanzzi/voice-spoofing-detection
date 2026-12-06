"""Read-only H9 comparison from the two completed Stage 14 score files (D50)."""
from __future__ import annotations

import argparse
import json
from dataclasses import asdict
from pathlib import Path

import numpy as np

from src.evaluation.bootstrap import bootstrap_ci
from src.evaluation.clip_scores import read_clip_scores
from src.evaluation.metrics import eer
from src.evaluation.run_registry import COMPLETED, RunRegistry
from src.evaluation.robustness import CONDITION_IDS, RobustnessError
from src.evaluation.stage14_run import CLIP_SCORES_DIR, CONDITIONS_DIR, RUN_REPORT
from src.preprocessing.validation import sha256_file

CONDITION = "white_gaussian_noise_10db"
MIN_GAIN = 0.05


def _verified_scores(root: Path, report_path: Path, registry: RunRegistry, role: str):
    report = json.loads(report_path.read_text(encoding="utf-8"))
    if (report.get("schema_version"), report.get("dataset"), report.get("split"),
            report.get("evaluation_purpose"), report.get("model_role"),
            report.get("model_kind")) != (
            1, "for", "test", "stage14_robustness", role,
            "cnn_bundle" if role == "cnn_bundle_seed" else "v2_bundle"):
        raise RobustnessError(f"{report_path}: wrong Stage 14 report identity")
    if set(report.get("conditions", {})) != set(CONDITION_IDS):
        raise RobustnessError(f"{report_path}: nine-condition grid differs")
    run_id, model_id = report["run_id"], report["model_id"]
    matches = [r for r in registry.records() if r.run_id == run_id and r.status == COMPLETED]
    if len(matches) != 1 or (matches[0].dataset, matches[0].split,
            matches[0].evaluation_purpose, matches[0].model_set,
            matches[0].code_commit) != (
            "for", "test", "stage14_robustness", (model_id,), report["code_commit"]):
        raise RobustnessError(f"{report_path}: no matching completed registry claim")
    if sha256_file(root / "claim.json") != report["claim_sha256"]:
        raise RobustnessError(f"{root}: claim hash differs")
    record = report["conditions"][CONDITION]
    folder = root / CONDITIONS_DIR / CONDITION / CLIP_SCORES_DIR
    csv_path = folder / f"{model_id}.csv"
    sidecar_path = folder / f"{model_id}.json"
    if (sha256_file(csv_path), sha256_file(sidecar_path)) != (
            record["csv_sha256"], record["sidecar_sha256"]):
        raise RobustnessError(f"{folder}: score hash differs from run report")
    scores = read_clip_scores(folder, model_id)
    if (scores.metadata["run_id"], scores.metadata["model_role"],
            scores.metadata["model_artifact_sha256"], scores.metadata["n_rows"],
            scores.metadata["evaluation_purpose"]) != (
            run_id, role, report["model_artifact_sha256"], record["n_rows"],
            "stage14_robustness"):
        raise RobustnessError(f"{folder}: score identity differs from run report")
    return report, scores


def compare_h9(*, registry_path, v1_root, v1_evidence_report, v2_root) -> dict:
    """Verify stored score provenance and compute the paired group bootstrap; no audio is read."""
    v1_root, v2_root = Path(v1_root), Path(v2_root)
    v1_evidence_report = Path(v1_evidence_report)
    if sha256_file(v1_root / RUN_REPORT) != sha256_file(v1_evidence_report):
        raise RobustnessError("Drive v1 run report differs from committed v1 evidence")
    registry = RunRegistry(registry_path)
    v1, old = _verified_scores(v1_root, v1_evidence_report, registry, "cnn_bundle_seed")
    v2, new = _verified_scores(v2_root, v2_root / RUN_REPORT, registry, "v2_bundle_seed")
    if v1["run_id"] == v2["run_id"]:
        raise RobustnessError("v1 and v2 must be separate completed runs")
    if (old.clip_id, old.label, old.group_id, old.metadata["manifest_sha256"]) != (
            new.clip_id, new.label, new.group_id, new.metadata["manifest_sha256"]):
        raise RobustnessError("H9 requires identical test clip IDs, labels, groups and F2 manifest")
    labels = np.asarray([label == "FAKE" for label in old.label], dtype=np.int8)

    def difference(indices: np.ndarray) -> float:
        return eer(labels[indices], old.raw_score[indices])[0] - eer(
            labels[indices], new.raw_score[indices])[0]

    paired = bootstrap_ci(difference, len(labels), clusters=old.group_id,
                          n_resamples=2000, seed=2026, confidence=0.95)
    old_eer, new_eer = eer(labels, old.raw_score)[0], eer(labels, new.raw_score)[0]
    return {
        "schema_version": 1, "hypothesis": "H9", "condition_id": CONDITION,
        "n_clips": len(labels), "n_groups": len(set(old.group_id)),
        "f2_manifest_sha256": old.metadata["manifest_sha256"],
        "registry_sha256": sha256_file(Path(registry_path)),
        "v1_report_sha256": sha256_file(v1_evidence_report),
        "v2_report_sha256": sha256_file(v2_root / RUN_REPORT),
        "v1_score_csv_sha256": v1["conditions"][CONDITION]["csv_sha256"],
        "v2_score_csv_sha256": v2["conditions"][CONDITION]["csv_sha256"],
        "v1_run_id": v1["run_id"], "v2_run_id": v2["run_id"],
        "v1_model_id": v1["model_id"], "v2_model_id": v2["model_id"],
        "v1_degraded_eer": old_eer, "v2_degraded_eer": new_eer,
        "paired_eer_gain_v1_minus_v2": asdict(paired),
        "minimum_absolute_gain": MIN_GAIN,
        "h9_supported": paired.estimate >= MIN_GAIN and paired.low > 0,
        "v2_family_label": "unseen_training_family",
        "v1_family_label": "training_family_not_assumed",
    }


def main(argv=None) -> None:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--v1-root", type=Path, required=True)
    parser.add_argument("--v1-evidence-report", type=Path, required=True)
    parser.add_argument("--v2-root", type=Path, required=True)
    args = parser.parse_args(argv)
    result = compare_h9(registry_path=args.registry, v1_root=args.v1_root,
                        v1_evidence_report=args.v1_evidence_report, v2_root=args.v2_root)
    print(json.dumps(result, sort_keys=True, indent=2))


if __name__ == "__main__":
    main()
