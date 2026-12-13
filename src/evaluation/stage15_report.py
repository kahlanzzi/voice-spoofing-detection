"""FoR-only Stage 15, from accepted Stage 11 score files; never inference.

Inputs are bound to the committed accepted v1/v2 metrics report digests. Only
the bundle seeds carry frozen calibrated probabilities; baseline and other
seeds are explicitly inapplicable. There is no generic dataset/score argument.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from src.evaluation.clip_scores import read_clip_scores
from src.evaluation.reliability import reliability, sigmoid_logits
from src.risk.decisions import three_way_decisions
from src.risk.policy import RiskPolicy

REPO = Path(__file__).resolve().parents[2]
SOURCES = {
    "v1": {"evidence": "docs/audit_evidence/stage11_run",
           "metrics_sha256": "28b458020f35d7e411f30d369e9afe982a59ddb5f530ce854e5fd94cf89c79ae",
           "policy": "docs/audit_evidence/stage10_risk/risk_policy.json",
           "model_id": "cnn-v1-seed0", "role": "cnn_bundle_seed"},
    "v2": {"evidence": "docs/audit_evidence/stage11_v2_run",
           "metrics_sha256": "e5dacb00779edf0acf37500805d5e250be4c1a8a062bbc6a5efef6b5b9891750",
           "policy": "docs/audit_evidence/v2_risk/risk_policy.json",
           "model_id": "crnn-v2-seed1", "role": "v2_bundle_seed"},
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def _require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


def load_accepted_scores(scores_dir: Path, source: dict):
    """Verify accepted report, frozen policy, sidecar and exact F2 test membership."""
    metrics_path = REPO / source["evidence"] / "metrics_report.json"
    _require(sha256(metrics_path) == source["metrics_sha256"], "accepted metrics report hash mismatch")
    metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
    run = metrics["run"]
    _require(run["dataset"] == "for" and run["split"] == "test" and
             run["evaluation_purpose"] == "stage11_test", "requires accepted FoR test evidence")
    _require(all(check["passed"] is True for check in metrics["checks"].values()), "Stage 11 checks failed")
    model = source["model_id"]
    _require(run["bundle_model_id"] == model, "bundle seed differs from accepted report")
    expected = metrics["inputs"]["clip_scores"][model]
    csv_path, sidecar = scores_dir / f"{model}.csv", scores_dir / f"{model}.json"
    _require(sha256(csv_path) == expected["csv_sha256"], "score CSV hash mismatch")
    _require(sha256(sidecar) == expected["sidecar_sha256"], "score sidecar hash mismatch")
    scores = read_clip_scores(scores_dir, model)
    meta = scores.metadata
    _require(meta["run_id"] == run["run_id"] and meta["evaluation_purpose"] == "stage11_test"
             and meta["model_role"] == source["role"], "score identity mismatch")
    manifest = REPO / "data/manifests/for2sec_frozen_manifest.csv"
    _require(sha256(manifest) == metrics["inputs"]["manifest_sha256"] == meta["manifest_sha256"],
             "FoR manifest hash mismatch")
    with manifest.open(encoding="utf-8", newline="") as handle:
        rows = [row for row in csv.DictReader(handle) if row["split"] == "test"]
    rows.sort(key=lambda row: row["path"])
    _require(list(scores.clip_id) == [row["path"] for row in rows], "FoR test membership differs")
    _require(list(scores.label) == [row["label"] for row in rows], "FoR test labels differ")
    _require(list(scores.group_id) == [row["group"] for row in rows], "FoR test groups differ")
    _require(len(rows) == run["n_clips"], "FoR row count differs")
    policy_path = REPO / source["policy"]
    _require(sha256(policy_path) == metrics["inputs"]["risk_policy_sha256"], "frozen policy hash mismatch")
    policy = RiskPolicy.from_json(policy_path.read_text(encoding="utf-8"))
    calibrated = policy.calibration.transform(scores.raw_score)
    # The accepted file hashes are authoritative. exp() can differ by a few
    # float64 ulps across platforms; never replace the stored probabilities.
    tolerance = 8 * np.finfo(np.float64).eps
    _require(scores.p is not None and np.allclose(calibrated, scores.p, rtol=0, atol=tolerance),
             "stored p differs from frozen calibration")
    labels = three_way_decisions(scores.p, policy.threshold, policy.half_width)
    _require(labels.tolist() == list(scores.prediction), "stored labels differ from frozen policy")
    provenance = {"model_id": model, "run_id": run["run_id"], "source_commit": run["code_commit"],
                  "accepted_metrics_sha256": source["metrics_sha256"], **expected,
                  "policy_sha256": sha256(policy_path), "manifest_sha256": sha256(manifest),
                  "calibration_check_atol": tolerance,
                  "calibration_max_abs_delta": float(np.max(np.abs(calibrated - scores.p)))}
    return scores, policy, provenance


def model_calibration(scores, policy: RiskPolicy) -> dict:
    """Descriptive probabilities and frozen-band summaries; no fitting/tuning."""
    y = np.array([1 if label == "FAKE" else 0 for label in scores.label])
    before = reliability(y, sigmoid_logits(scores.raw_score))
    after = reliability(y, scores.p)
    deferred = np.array(scores.prediction) == "uncertain"
    errors = (scores.p >= policy.threshold) != y
    subsets = {}
    for name, mask in (("inside_uncertain_band", deferred), ("outside_uncertain_band", ~deferred)):
        n = int(mask.sum())
        count = int(errors[mask].sum())
        subsets[name] = {"n": n, "forced_binary_errors": count,
                         "forced_binary_error_rate": count / n if n else None}
    return {"before": before, "after": after, "ece_after_minus_before": after["ece"] - before["ece"],
            "policy_version": policy.version, "threshold": policy.threshold,
            "uncertain_band": [policy.threshold - policy.half_width, policy.threshold + policy.half_width],
            "n_deferred": int(deferred.sum()), "deferral_rate": float(deferred.mean()),
            "val_b_deferral_on_fit": policy.deferral_on_fit, "val_b_target_deferral": policy.target_deferral,
            "deferral_test_minus_val_b_fit": float(deferred.mean()) - policy.deferral_on_fit,
            "band_subsets": subsets}


def build_report(*, v1_scores: Path, v2_scores: Path) -> dict:
    loaded = {name: load_accepted_scores(folder, SOURCES[name])
              for name, folder in (("v1", v1_scores), ("v2", v2_scores))}
    _require(loaded["v1"][0].clip_id == loaded["v2"][0].clip_id, "v1/v2 clip identities differ")
    return {"schema_version": 1, "dataset": "for", "split": "test", "stage": 15,
            "conventions": {"bins": 10, "edges": "[0,.1), ... [.9,1]", "positive": "FAKE/spoof",
                "ece": "sum(n_bin/n * abs(mean_p - spoof_frequency)) over all test rows",
                "before": "sigmoid(raw BCE logit), without fitted calibration",
                "after": "stored p, checked against the frozen FoR val-B calibration",
                "band_error": "forced binary at frozen threshold; uncertain is not treated as an error",
                "empty_bins": "null means, zero ECE contribution", "analysis": "descriptive point estimates"},
            "models": {name: {"inputs": inputs, **model_calibration(scores, policy)}
                       for name, (scores, policy, inputs) in loaded.items()},
            "not_applicable": {"baseline-v1": "raw SVM scores are not probabilities; no fitted probability calibration",
                               "other_seeds": "no frozen risk policy (D45)"},
            "H3": {"status": "not established", "reason": "external comparison unavailable under D74"},
            "RQ4_external_shift": {"status": "unavailable under D74"},
            "acceptance": "pending Donia review and D32 teach-back"}


def write_report(report: dict, out: Path) -> None:
    """Write aggregate-only JSON, CSV, Markdown and Matplotlib figures into a new folder."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    _require(not out.exists(), "output already exists; choose a new folder")
    _require(not out.resolve().is_relative_to(REPO.resolve()), "output must be outside the repository")
    report = {**report, "runtime": {"python": platform.python_version(), "numpy": np.__version__,
                                   "matplotlib": matplotlib.__version__}}
    report["analysis_commit"] = subprocess.check_output(
        ["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True)
    _require(not dirty.strip(), "analysis requires a clean checkout")
    out.mkdir(parents=True, exist_ok=False)
    (out / "calibration_report.json").write_text(json.dumps(report, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    table = io.StringIO(newline="")
    writer = csv.writer(table, lineterminator="\n")
    writer.writerow(["model", "view", "bin", "lower", "upper", "count", "n_spoof", "mean_p", "spoof_frequency", "ece_contribution"])
    summary = ["# Stage 15 — FoR test calibration", "", "Descriptive, pending review. No external result; H3 not established.", "",
               "| Model | N | ECE before | ECE after | After − before | Deferral |", "|---|---:|---:|---:|---:|---:|"]
    for name, model in report["models"].items():
        summary.append(f"| {name} | {model['after']['n']} | {model['before']['ece']:.8f} | {model['after']['ece']:.8f} | {model['ece_after_minus_before']:.8f} | {model['deferral_rate']:.8f} |")
        fig, axes = plt.subplots(1, 2, figsize=(10, 4), layout="constrained")
        for view in ("before", "after"):
            bins = model[view]["bins"]
            nonempty = [row for row in bins if row["count"]]
            axes[0].plot([row["mean_p"] for row in nonempty], [row["spoof_frequency"] for row in nonempty], "o-", label=view)
            axes[1].step([row["lower"] for row in bins] + [1], [row["count"] for row in bins] + [bins[-1]["count"]], where="post", label=view)
            for row in bins:
                writer.writerow([name, view, row["index"], row["lower"], row["upper"], row["count"], row["n_spoof"], row["mean_p"], row["spoof_frequency"], row["ece_contribution"]])
        axes[0].plot([0, 1], [0, 1], "k--", label="perfect calibration")
        axes[0].set(xlim=(0, 1), ylim=(0, 1), xlabel="Mean predicted P(spoof)", ylabel="Observed spoof frequency")
        axes[1].set(xlim=(0, 1), xlabel="Predicted P(spoof)", ylabel="Test clips per bin")
        for ax in axes:
            ax.legend()
        fig.suptitle(f"{name}: FoR test — ten equal-width bins")
        svg = io.StringIO()
        with matplotlib.rc_context({"svg.hashsalt": "stage15"}):
            fig.savefig(svg, format="svg", metadata={"Date": None})
        # Matplotlib writes CRLF and trailing path whitespace on Windows.
        # Normalize the export itself before hashing, rather than Git filters.
        (out / f"reliability_{name}.svg").write_text(
            "\n".join(line.rstrip() for line in svg.getvalue().splitlines()) + "\n",
            encoding="utf-8", newline="\n")
        fig.savefig(out / f"reliability_{name}.png", dpi=150)
        plt.close(fig)
    summary += ["", "Bins: [0,.1), … [.9,1]. Empty-bin means are null; all test rows enter ECE.",
                "Before = sigmoid(raw logit); after = frozen calibrated p. No refitting, retuning or inference.",
                "Baseline and other seeds have no applicable frozen probability calibration.",
                "H3 and the external RQ4 comparison are unavailable under D74.",
                "Review the JSON for exact counts, hashes, frozen-band denominators and runtime provenance."]
    (out / "reliability_bins.csv").write_text(table.getvalue(), encoding="utf-8", newline="\n")
    (out / "calibration_report.md").write_text("\n".join(summary) + "\n", encoding="utf-8", newline="\n")
    files = sorted(path for path in out.iterdir() if path.is_file())
    (out / "SHA256SUMS.txt").write_text("".join(f"{sha256(path)}  {path.name}\n" for path in files), encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v1-scores", required=True, type=Path, help="accepted Stage 11 v1 clip_scores folder")
    parser.add_argument("--v2-scores", required=True, type=Path, help="accepted Stage 11 v2 clip_scores folder")
    parser.add_argument("--out", required=True, type=Path, help="new folder outside the repository")
    args = parser.parse_args()
    report = build_report(v1_scores=args.v1_scores, v2_scores=args.v2_scores)
    write_report(report, args.out)
    print(f"Stage 15 FoR report: {args.out}; acceptance pending review")


if __name__ == "__main__":
    main()
