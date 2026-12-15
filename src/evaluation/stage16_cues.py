"""H7 and D43 from verified FoR F3 cues and accepted Stage 11 saved scores."""
from __future__ import annotations
import argparse
import ast
import csv
import json
from pathlib import Path
import platform
import subprocess
import numpy as np
from src.evaluation.clip_scores import read_clip_scores
from src.evaluation.cue_analysis import correlation, quartile_table, silence_comparison
from src.evaluation.for_cue_metadata import (COLUMNS, CONFIG_SHA256, F3_COMMIT,
    MANIFEST_SHA256, PROFILE_FINGERPRINT, verified_manifest)
from src.evaluation.stage15_report import REPO, SOURCES, load_accepted_scores, sha256
from src.evaluation.stage16_report import verify_baseline


def load_metadata(folder, record_sha256):
    """Bind numeric cues to their supplied provenance hash and exact frozen membership."""
    folder = Path(folder)
    record_path = folder / "provenance.json"
    if sha256(record_path) != record_sha256:
        raise ValueError("metadata provenance hash mismatch")
    record = json.loads(record_path.read_text(encoding="utf-8"))
    expected = {"schema_version": 1, "dataset": "for", "rows": 15062,
        "train_rows": 12404, "test_rows": 2658, "manifest_sha256": MANIFEST_SHA256,
        "config_sha256": CONFIG_SHA256, "profile_fingerprint": PROFILE_FINGERPRINT,
        "f3_implementation_commit": F3_COMMIT, "every_audio_hash_verified": True,
        "generator_commit": "16aee086bf0f4d922c67dd5bf2954703865a2d4d"}
    if any(record.get(k) != v for k, v in expected.items()):
        raise ValueError("F3 metadata provenance differs from frozen inputs")
    source = subprocess.check_output(["git", "-C", str(REPO), "show",
                                     F3_COMMIT + ":src/preprocessing/validation.py"], text=True)
    function = next(n for n in ast.parse(source).body if isinstance(n, ast.FunctionDef) and n.name == "shortcut_stats")
    import hashlib
    if record["shortcut_stats_source_sha256"] != hashlib.sha256(ast.get_source_segment(source, function).strip().encode()).hexdigest():
        raise ValueError("metadata shortcut implementation mismatch")
    table = folder / "for_f3_cues.csv"
    if sha256(table) != record["csv_sha256"]:
        raise ValueError("metadata CSV hash mismatch")
    with table.open(encoding="utf-8", newline="") as handle:
        reader = csv.DictReader(handle)
        if tuple(reader.fieldnames) != COLUMNS:
            raise ValueError("metadata columns differ")
        rows = list(reader)
    frozen = verified_manifest(REPO / "data/manifests/for2sec_frozen_manifest.csv")
    if len(rows) != len(frozen):
        raise ValueError("metadata row count mismatch")
    result = {}
    for row, expected_row in zip(rows, frozen, strict=True):
        if any(row[k] != expected_row[k] for k in COLUMNS[:4]):
            raise ValueError("metadata identity/order mismatch")
        silence, rms = float(row["silence_frac"]), float(row["rms_dbfs"])
        if not np.isfinite([silence, rms]).all() or not 0 <= silence <= 1 or not -240 <= rms <= 1e-8:
            raise ValueError("metadata cue out of range")
        result[row["path"]] = row | {"silence_frac": silence, "rms_dbfs": rms}
    return result, record


def verify_other_seed(folder, model_id, reference, metrics):
    """Accept only the hash-bound Stage 11 other-seed raw outputs, never predictions."""
    expected = metrics["inputs"]["clip_scores"][model_id]
    for suffix, key in (("csv", "csv_sha256"), ("json", "sidecar_sha256")):
        if sha256(Path(folder) / f"{model_id}.{suffix}") != expected[key]:
            raise ValueError("other-seed file hash mismatch")
    scores = read_clip_scores(folder, model_id)
    if (scores.clip_id, scores.label, scores.group_id) != (reference.clip_id, reference.label, reference.group_id):
        raise ValueError("other-seed FoR identities differ")
    if scores.metadata["run_id"] != reference.metadata["run_id"] or scores.metadata["model_role"] != "cnn_other_seed":
        raise ValueError("other-seed run differs")
    return scores, expected


def analyze_model(scores, cutoff, rows, *, n_resamples=2000):
    """Same paired score rows; training cues determine every boundary."""
    labels, groups = np.asarray(scores.label), np.asarray(scores.group_id)
    test = [rows[p] for p in scores.clip_id]
    train = [r for r in rows.values() if r["split"] == "train"]
    silence = np.array([r["silence_frac"] for r in test])
    rms = np.array([r["rms_dbfs"] for r in test])
    predicted = (scores.p if scores.p is not None else scores.raw_score) >= cutoff
    real = labels == "REAL"
    train_real = [r["silence_frac"] for r in train if r["label"] == "REAL"]
    h7 = silence_comparison(train_real, silence[real], predicted[real], groups[real].tolist(), n_resamples=n_resamples)
    other = np.array([r["subgroup"] == "FAKE_other" for r in test])
    # Subgroup is attached from F2 in build_report, never supplied by the cue file.
    h7["FAKE_other_spearman"] = correlation((scores.p if scores.p is not None else scores.raw_score)[other],
                                            silence[other], groups[other].tolist(), n_resamples=n_resamples)
    h7["FAKE_other_score"] = "calibrated p" if scores.p is not None else "baseline raw margin (p not applicable)"
    d43 = {}
    for label in ("REAL", "FAKE"):
        use = labels == label
        d43[label] = {"spearman": correlation(scores.raw_score[use], rms[use], groups[use].tolist(),n_resamples=n_resamples),
            "quartiles": quartile_table([r["rms_dbfs"] for r in train if r["label"] == label],
                                        rms[use], scores.raw_score[use], predicted[use])}
    return {"threshold": float(cutoff), "H7_silence": h7, "D43_loudness": d43}


def build_report(metadata, metadata_sha256, v1_scores, v2_scores, baseline_scores, other_scores):
    cues, record = load_metadata(metadata, metadata_sha256)
    frozen = verified_manifest(REPO / "data/manifests/for2sec_frozen_manifest.csv")
    for row in frozen:
        cues[row["path"]]["subgroup"] = row["subgroup"]
    v1, p1, i1 = load_accepted_scores(v1_scores, SOURCES["v1"])
    v2, p2, i2 = load_accepted_scores(v2_scores, SOURCES["v2"])
    if (v1.clip_id, v1.label, v1.group_id) != (v2.clip_id, v2.label, v2.group_id):
        raise ValueError("v1/v2 FoR row identities differ")
    metrics = json.loads((REPO / SOURCES["v1"]["evidence"] / "metrics_report.json").read_text())
    baseline, threshold, ib = verify_baseline(Path(baseline_scores), v1, metrics)
    models = {}
    for name, scores, cutoff, provenance in (("cnn-v1-seed0", v1, p1.threshold, i1),
                    ("baseline-v1", baseline, threshold, ib), ("crnn-v2-seed1", v2, p2.threshold, i2)):
        models[name] = {"inputs": provenance, **analyze_model(scores, cutoff, cues)}
        models[name]["D43_primary"] = name in ("cnn-v1-seed0", "baseline-v1")
        if name != "cnn-v1-seed0":
            result = models[name]["H7_silence"]
            result["criterion_met_descriptively"] = result["outcome"] == "supported"
            result["outcome"] = "descriptive only"
    others = {}
    for seed in (1, 2):
        name = f"cnn-v1-seed{seed}"
        scores, provenance = verify_other_seed(other_scores, name, v1, metrics)
        test = [cues[p] for p in scores.clip_id]
        labels = np.array(scores.label)
        others[name] = {"inputs": provenance, "descriptive_raw_only": {
            label: correlation(scores.raw_score[labels == label],
                   np.array([r["rms_dbfs"] for r in test])[labels == label],
                   np.array(scores.group_id)[labels == label].tolist()) for label in ("REAL", "FAKE")}}
    return {"schema_version": 1, "stage": 16, "dataset": "for",
        "metadata": {"provenance_sha256": metadata_sha256, **record},
        "models": models, "other_v1_seeds": others,
        "acceptance": "computed, awaiting Donia review and independent D32 teach-back",
        "rules": {"bootstrap": "D14-group 2000 resamples, seed 2026, 95% percentile; invalid draws counted",
            "H7": "v1 only; top-bottom REAL false-synthetic >= .05 and CI low > 0; baseline/v2 descriptive",
            "D43": "four primary intervals: v1 bundle and baseline x REAL/FAKE; all reported; no multiplicity correction; association only",
            "v2": "descriptive only", "train_only": "all silence/RMS quartiles determined from train; ties enter lower RMS bin",
            "missing_speakers": "FoR lacks verified speaker IDs; D14 groups are duplicate clusters",
            "scope": "no model inference, audio read, refit, new decision threshold or external result"}}


def write_report(report, out):
    out = Path(out)
    if out.exists() or out.resolve().is_relative_to(REPO.resolve()):
        raise ValueError("analysis output must be new and outside Git")
    commit = subprocess.check_output(["git", "-C", str(REPO), "rev-parse", "HEAD"], text=True).strip()
    if subprocess.check_output(["git", "-C", str(REPO), "status", "--porcelain"], text=True).strip():
        raise ValueError("analysis requires a clean committed checkout")
    data = report | {"analysis_commit": commit, "runtime": {"python": platform.python_version(), "numpy": np.__version__}}
    out.mkdir(parents=True)
    (out / "cue_report.json").write_text(json.dumps(data, indent=2, sort_keys=True, allow_nan=False)+"\n",encoding="utf-8",newline="\n")
    lines = ["# Stage 16 — H7/D43 FoR diagnostics", "", data["acceptance"], "",
             "| Model | H7 status (v1 hypothesis only) | Top-minus-bottom | 95% CI |", "|---|---|---:|---|"]
    for name, model in data["models"].items():
        h = model["H7_silence"]
        lines.append(f"| {name} | {h['outcome']} | {h.get('estimate')} | {h.get('ci')} |")
    lines += ["", "D43: all primary intervals and quartile denominators are in cue_report.json.",
              "Associations are exploratory, not causal; no model or threshold change follows.",
              "V2/baseline H7 comparisons and other-seed correlations are descriptive only."]
    (out / "cue_report.md").write_text("\n".join(lines)+"\n",encoding="utf-8",newline="\n")
    (out / "SHA256SUMS.txt").write_text("".join(f"{sha256(out/f)}  {f}\n" for f in ("cue_report.json","cue_report.md")),encoding="utf-8",newline="\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("metadata", "v1-scores", "v2-scores", "baseline-scores", "other-scores", "out"):
        parser.add_argument("--"+key, required=True, type=Path)
    parser.add_argument("--metadata-sha256", required=True)
    args = parser.parse_args()
    report = build_report(args.metadata,args.metadata_sha256,args.v1_scores,args.v2_scores,args.baseline_scores,args.other_scores)
    write_report(report,args.out)
    print(f"FoR H7/D43 report saved: {args.out}; independent review pending")


if __name__ == "__main__":
    main()
