"""FoR-only Stage 16 score diagnostics; waveform-cue evidence remains separate.

Consumes the accepted Stage 11 v1/v2 bundle score files and baseline-v1 only.
No audio/model, external inputs, fitting, scoring or registry access.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
from pathlib import Path
import platform
import subprocess

import numpy as np

from src.evaluation.clip_scores import read_clip_scores
from src.evaluation.error_analysis import score_diagnostics
from src.evaluation.stage15_report import REPO, SOURCES, load_accepted_scores, sha256


def verify_baseline(folder: Path, reference, metrics: dict):
    """Bind the saved baseline to accepted Stage 11 hashes and identical FoR rows."""
    expected = metrics["inputs"]["clip_scores"]["baseline-v1"]
    for suffix, key in (("csv", "csv_sha256"), ("json", "sidecar_sha256")):
        if sha256(folder / f"baseline-v1.{suffix}") != expected[key]:
            raise ValueError(f"accepted baseline {suffix} hash mismatch")
    scores = read_clip_scores(folder, "baseline-v1")
    if (scores.clip_id != reference.clip_id or scores.label != reference.label
            or scores.group_id != reference.group_id):
        raise ValueError("baseline FoR row identities differ")
    meta = scores.metadata
    if (meta["run_id"] != reference.metadata["run_id"] or meta["model_role"] != "baseline"
            or meta["manifest_sha256"] != reference.metadata["manifest_sha256"]
            or meta["evaluation_purpose"] != reference.metadata["evaluation_purpose"]):
        raise ValueError("baseline run identity differs")
    threshold = metrics["models"]["baseline-v1"]["frozen"]["threshold_on_raw_score"]
    predictions = np.where(scores.raw_score >= threshold, "synthetic", "authentic")
    if not np.array_equal(predictions, scores.prediction):
        raise ValueError("baseline verdicts differ from frozen D29 threshold")
    return scores, float(threshold), {**expected, "model_id": "baseline-v1", "run_id": meta["run_id"],
                                    "manifest_sha256": meta["manifest_sha256"]}


def build_report(*, v1_scores: Path, v2_scores: Path, baseline_scores: Path) -> dict:
    """Report eligible diagnostics; do not substitute aggregates for missing cues."""
    v1, p1, i1 = load_accepted_scores(v1_scores, SOURCES["v1"])
    v2, p2, i2 = load_accepted_scores(v2_scores, SOURCES["v2"])
    if (v1.clip_id, v1.label, v1.group_id) != (v2.clip_id, v2.label, v2.group_id):
        raise ValueError("v1/v2 FoR identities differ")
    metrics = json.loads((REPO / SOURCES["v1"]["evidence"] / "metrics_report.json").read_text(encoding="utf-8"))
    baseline, threshold, ib = verify_baseline(baseline_scores, v1, metrics)
    # Stage 15 has already checked exact frozen split membership and its hash.
    # This join adds subgroup metadata only; it cannot select a different split.
    with (REPO / "data/manifests/for2sec_frozen_manifest.csv").open(encoding="utf-8", newline="") as handle:
        manifest = {row["path"]: row for row in csv.DictReader(handle)}
    subgroups = [manifest[path]["subgroup"] for path in v1.clip_id]
    models = {}
    for name, scores, cutoff, inputs in (("cnn-v1-seed0", v1, p1.threshold, i1),
            ("crnn-v2-seed1", v2, p2.threshold, i2), ("baseline-v1", baseline, threshold, ib)):
        models[name] = {"inputs": inputs, **score_diagnostics(scores, cutoff, subgroups)}
    return {"schema_version": 1, "stage": 16, "dataset": metrics["run"]["dataset"],
            "split": metrics["run"]["split"], "acceptance": "partial computation; awaiting cue metadata and Donia/D32 review",
            "models": models, "conventions": {
                "positive": "FAKE/spoof", "forced_binary": "p >= frozen threshold, baseline raw >= frozen D29 threshold",
                "deferral": "stored uncertain labels; not a wrong reported verdict",
                "confidence": "FR-06 round(max(p,1-p),2); ten equal-width descriptive bins; p=1 in last bin",
                "empty_denominator": "null, never zero", "subgroups": "exact F2 metadata join",
                "claims": "descriptive point estimates; no tuning, causal inference or model selection"},
            "H5_v1": {"source": "accepted Stage 11 v1 metrics report; reused without retesting",
                      "source_sha256": SOURCES["v1"]["metrics_sha256"], "accepted_result": metrics["hypotheses"]["H5"]},
            "v2_subgroups": "descriptive only; H5 is a v1 hypothesis",
            "pending": {"H7": "requires per-clip F3 silence_frac and REAL train-derived quartiles",
                        "D43": "requires per-clip F3 rms_dbfs and class-specific train-derived quartiles; raw scores of CNN seeds 1-2 also needed for descriptive rows"},
            "speaker_analysis": {"status": "unavailable", "reason": "FoR has no verified speaker metadata; D14 duplicate groups and fileN tokens are not speakers (D14, dataset audit section 2)"},
            "threat_links": {
                "T1": "FoR forced-binary false-authentic errors; limited to this in-domain package",
                "T2": "no accepted external evidence under D74",
                "T3_T4": "degradation and narrowband threats require Stage 14; clean scores cannot establish them",
                "T5": "reuse v1 H5 subgroup recall and its accepted interval; v2 descriptive only",
                "T6": "confidence/deferral diagnostics are in-domain; no external-shift conclusion",
                "T7": "silence shortcut interpretation awaits H7 metadata; no pipeline cause established"}}


def write_report(report: dict, out: Path) -> None:
    """Export aggregate counts only into a fresh folder outside the checkout."""
    if out.exists() or out.resolve().is_relative_to(REPO.resolve()):
        raise ValueError("output must be new and outside the repository")
    commit = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    dirty = subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True)
    if dirty.strip():
        raise ValueError("report requires a clean committed checkout")
    data = {**report, "analysis_commit": commit,
            "runtime": {"python": platform.python_version(), "numpy": np.__version__}}
    table = io.StringIO(newline="")
    fields = ["model", "view", "slice", *next(iter(data["models"].values()))["overall"].keys()]
    writer = csv.DictWriter(table, fieldnames=fields, lineterminator="\n")
    writer.writeheader()
    lines = ["# Stage 16 — FoR saved-score diagnostics", "", "Partial computation; cue metadata and independent review pending.", "",
             "| Model | N | Forced false synthetic | Forced false authentic | Deferred | Wrong non-deferred / non-deferred |",
             "|---|---:|---:|---:|---:|---:|"]
    for name, model in data["models"].items():
        overall = model["overall"]
        lines.append(f"| {name} | {overall['n']} | {overall['false_synthetic_forced']} | {overall['false_authentic_forced']} | {overall['n_deferred']} | {overall['wrong_non_deferred']} / {overall['n_non_deferred']} |")
        slices = [("overall", "all", overall)]
        slices += [(view, key, row) for view in ("subgroups", "deferral") for key, row in model[view].items()]
        for row in model["confidence"].get("bins", []):
            slices.append(("confidence", str(row["index"]), {key: row[key] for key in overall}))
        for view, key, row in slices:
            writer.writerow({"model": name, "view": view, "slice": key, **row})
    h5 = data["H5_v1"]["accepted_result"]
    lines += ["", f"Accepted v1 H5: {h5['outcome']}; recall difference {h5['estimate']}, 95% CI [{h5['ci']['low']}, {h5['ci']['high']}].",
              "This does not prove absence of shortcuts. V2 subgroup observations are descriptive.",
              "H7 and D43 are pending F3 per-clip cues; aggregate Stage 6 AUCs cannot replace them.",
              "Speaker analysis is unavailable for FoR; duplicate groups are not speaker IDs.",
              "No external analysis under D74. See JSON for slice counts, denominators and threat limits."]
    out.mkdir(parents=True)
    (out / "error_report.json").write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False) + "\n", encoding="utf-8", newline="\n")
    (out / "error_slices.csv").write_text(table.getvalue(), encoding="utf-8", newline="\n")
    (out / "error_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    files = sorted(out.iterdir())
    (out / "SHA256SUMS.txt").write_text("".join(f"{sha256(path)}  {path.name}\n" for path in files), encoding="utf-8", newline="\n")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("v1-scores", "v2-scores", "baseline-scores", "out"):
        parser.add_argument("--" + name, required=True, type=Path)
    args = parser.parse_args()
    report = build_report(v1_scores=args.v1_scores, v2_scores=args.v2_scores, baseline_scores=args.baseline_scores)
    write_report(report, args.out)
    print(f"Stage 16 partial FoR report: {args.out}; H7/D43 and review pending")


if __name__ == "__main__":
    main()
