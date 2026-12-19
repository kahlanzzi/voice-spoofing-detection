"""Offline D76 preparation and comparison. Assets and run outputs stay outside Git."""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
import hashlib
import json
import math
from pathlib import Path
import platform
import re
import subprocess
import sys
import time

import numpy as np

DEADLINE = datetime(2026, 12, 21, 11, tzinfo=timezone.utc)
PROTOCOL = "bef384383441172084456c2201fd6e7081925c73"
MODEL_REVISION = "cb356ae5ecba92fda33dcc01f1d797230b26f24c"
MODEL_HASH = "b516992c4d866942045d788c33455e2c3fa06bb2d3a5c5ffbf72905af0e45569"
F5_HASH = "64d7464ebb5e967d1dcd942db6ef9c73e0c280ff835ebffc57bea9cfca8ba484"
# Includes the identified XLS-R pretraining sources as required by D76's 'all sources'.
EXCLUDED = (
    "asvspoof5", "cdadd", "cvoicefake", "cfad", "librispeech", "libritts",
    "ami", "minds14", "voicedeepfakecodecs2026", "for", "deepvoice",
    "mls", "multilinguallibrispeech", "voxpopuli", "commonvoice", "babel", "voxlingua107",
)
STATES = ("authentic", "synthetic", "uncertain", "no_speech")
CONDITIONS = ("direct", "matched_codec", "physical_replay")


def digest(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf8"))


def save_new(path: Path, value) -> None:
    with path.open("x", encoding="utf8", newline="\n") as f:
        json.dump(value, f, indent=2, allow_nan=False)
        f.write("\n")


def before_deadline(now: datetime | None = None) -> None:
    if (now or datetime.now(timezone.utc)) >= DEADLINE:
        raise ValueError("D76 deadline passed; stop and report not completed")


def external_output(path: Path) -> None:
    repo = Path(__file__).resolve().parents[1]
    if path.resolve().is_relative_to(repo):
        raise ValueError("pilot run outputs must stay outside the Git repository")


def canonical(value: str) -> str:
    return re.sub("[^a-z0-9]", "", value.lower())


def validate_manifest(data: dict, provenance: dict, manifest_sha: str, *, per_group: int = 100) -> None:
    """Validate declarations and linked evidence, without reading any audio.

    This cannot establish the truth of source evidence. Malak reviews that evidence.
    """
    if provenance.get("reviewed_manifest_sha256") != manifest_sha:
        raise ValueError("provenance record refers to another manifest")
    if provenance.get("reviewer") != "malakbensalemm" or not provenance.get("review_url", "").startswith("https://"):
        raise ValueError("data provenance review is missing")
    if data.get("schema") != 1 or data.get("protocol_commit") != PROTOCOL:
        raise ValueError("manifest schema or protocol revision mismatch")
    rows = data.get("clips")
    if not isinstance(rows, list) or not rows:
        raise ValueError("manifest must contain clips")
    ids, hashes = set(), set()
    counts = {(s, y): 0 for s in ("development", "heldout") for y in (0, 1)}
    groups = {s: {"speaker": set(), "source": set(), "voice": set(), "generator": set()}
              for s in ("development", "heldout")}
    evidence = provenance.get("sources", {})
    for row in rows:
        required = ("id", "path", "sha256", "split", "label", "speaker", "source",
                    "voice", "generator", "corpus", "license", "rights_url", "provenance_key")
        if any(k not in row or row[k] == "" for k in required):
            raise ValueError("incomplete clip metadata")
        if row["id"] in ids or row["sha256"] in hashes:
            raise ValueError("duplicate clip ID or bytes")
        if not re.fullmatch("[a-f0-9]{64}", row["sha256"]):
            raise ValueError("invalid audio SHA-256")
        split, label = row["split"], row["label"]
        if type(label) is not int or (split, label) not in counts:
            raise ValueError("invalid split or label")
        rel = Path(row["path"])
        if rel.is_absolute() or ".." in rel.parts or ":" in row["path"] or "\\" in row["path"]:
            raise ValueError("audio path must be relative under its dedicated root")
        corpus = canonical(row["corpus"])
        if not corpus or any(corpus == k or corpus.startswith(k) for k in EXCLUDED):
            raise ValueError("excluded source corpus")
        proof = evidence.get(row["provenance_key"], {})
        needed = ("speaker_separation_evidence", "source_separation_evidence", "rights_evidence")
        if (proof.get("status") != "eligible" or
                proof.get("corpus") != row["corpus"] or
                proof.get("speaker") != row["speaker"] or
                any(not proof.get(k) for k in needed)):
            raise ValueError("source rights or speaker separation not verified")
        if not row["rights_url"].startswith("https://"):
            raise ValueError("rights reference is missing")
        ids.add(row["id"])
        hashes.add(row["sha256"])
        for condition, variant in row.get("variants", {}).items():
            if condition not in CONDITIONS[1:]:
                raise ValueError("unknown condition")
            if variant.get("source_sha256") != row["sha256"] or not variant.get("acquisition_evidence"):
                raise ValueError("variant is missing its original source or acquisition evidence")
            vp = Path(variant.get("path", ""))
            if (not variant.get("path") or vp.is_absolute() or ".." in vp.parts or
                    ":" in variant["path"] or "\\" in variant["path"]):
                raise ValueError("variant path must be relative under its dedicated root")
            vh = variant.get("sha256", "")
            if not re.fullmatch("[a-f0-9]{64}", vh) or vh in hashes:
                raise ValueError("invalid or duplicate variant bytes")
            hashes.add(vh)
            if condition == "matched_codec" and not variant.get("transformation_command"):
                raise ValueError("codec command must be recorded before scoring")
        counts[split, label] += 1
        for kind in ("speaker", "source", "voice"):
            group = canonical(row[kind])
            if not group:
                raise ValueError("empty speaker/source identity")
            groups[split][kind].add(group)
        if label == 1:
            groups[split]["generator"].add(canonical(row["generator"]))
    if any(n != per_group for n in counts.values()):
        raise ValueError("each split must contain 100 genuine and 100 synthetic clips")
    for kind in groups["development"]:
        if groups["development"][kind] & groups["heldout"][kind]:
            raise ValueError(f"{kind} overlaps between development and heldout")


def make_plan(manifest: Path, provenance: Path, output: Path, approvals: Path) -> None:
    before_deadline()
    external_output(output)
    approved = read_json(approvals)
    actual = {x["login"]: x for x in approved.get("approvals", [])}
    if (approved.get("protocol_commit") != PROTOCOL or
            set(actual) != {"Doniaa00", "malakbensalemm", "kahlanzzi", "dridi-khalil"} or
            any(actual.get(name, {}).get("state") != "APPROVED"
                for name in ("Doniaa00", "malakbensalemm", "kahlanzzi")) or
            actual.get("dridi-khalil", {}).get("state") != "COMMENTED" or
            not approved.get("qualification") or
            any(not r.get("url", "").startswith(
                "https://github.com/kahlanzzi/voice-spoofing-detection/pull/308#")
                for r in actual.values())):
        raise ValueError("D76 approvals are missing or for another protocol")
    mh = digest(manifest)
    validate_manifest(read_json(manifest), read_json(provenance), mh)
    save_new(output, {
        "schema": 1, "protocol_commit": PROTOCOL, "created_at_utc": datetime.now(timezone.utc).isoformat(),
        "manifest_sha256": mh, "provenance_sha256": digest(provenance),
        "approvals_sha256": digest(approvals), "candidate_revision": MODEL_REVISION,
        "candidate_sha256": MODEL_HASH, "f5_manifest_sha256": F5_HASH,
        "window_s": 2, "sample_rate": 16000, "threads": 1,
        "conditions_required": ["direct", "matched_codec", "physical_replay"],
        "cutoff_rule": "minimise missed synthetic, then maximise synthetic recall under F5 development false-alarm and deferral limits",
        "runner_commit": code_identity()["commit"], "command": sys.argv,
    })


def decision(score: float | None, lower: float, upper: float) -> str:
    if score is None:
        return "no_speech"
    if not math.isfinite(score) or not 0 <= score <= 1:
        raise ValueError("score must be finite in [0, 1]")
    if not (math.isfinite(lower) and math.isfinite(upper) and 0 <= lower <= upper):
        raise ValueError("invalid cutoffs")
    return "authentic" if score < lower else "synthetic" if score >= upper else "uncertain"


def counts(labels: list[int], scores: list[float | None], lower: float, upper: float) -> dict:
    if len(labels) != len(scores) or not labels or set(labels) != {0, 1}:
        raise ValueError("both classes and paired labels/scores are required")
    matrix = [[0 for _ in STATES] for _ in (0, 1)]
    for label, score in zip(labels, scores):
        if type(label) is not int:
            raise ValueError("labels must be integers")
        matrix[label][STATES.index(decision(score, lower, upper))] += 1
    return dict(matrix=matrix, columns=list(STATES),
                false_alarm=matrix[0][1], missed=matrix[1][0], detected=matrix[1][1],
                deferred=sum(r[2] + r[3] for r in matrix))


def fit_cutoffs(labels: list[int], candidate: list[float | None], baseline: list[float | None],
                baseline_lower: float, baseline_upper: float) -> dict:
    reference = counts(labels, baseline, baseline_lower, baseline_upper)
    for value in candidate:
        decision(value, 0, 1)
    edges = sorted(set([0.0, math.nextafter(1.0, 2.0)] + [x for x in candidate if x is not None]))
    best = None
    for i, lower in enumerate(edges):
        for upper in edges[i:]:
            c = counts(labels, candidate, lower, upper)
            if c["false_alarm"] > reference["false_alarm"] or c["deferred"] > reference["deferred"]:
                continue
            key = (c["missed"], -c["detected"], c["false_alarm"], c["deferred"], lower, upper)
            if best is None or key < best[0]:
                best = key, {"lower": lower, "upper": upper, "development": c,
                             "f5_development": reference}
    if best is None:
        raise ValueError("no development operating point satisfies F5 constraints")
    return best[1]


def fake_score(logits: np.ndarray) -> float:
    x = np.asarray(logits, dtype=np.float64).reshape(-1)
    if x.shape != (2,) or not np.all(np.isfinite(x)):
        raise ValueError("expected two finite logits, fake class first")
    e = np.exp(x - x.max())
    return float(e[0] / e.sum())


def candidate_window(waveform: np.ndarray) -> np.ndarray:
    x = np.asarray(waveform, dtype=np.float32)
    if x.shape != (32000,) or not np.all(np.isfinite(x)):
        raise ValueError("candidate requires exactly two finite mono seconds at 16kHz")
    return ((x - x.mean()) / np.sqrt(x.var() + np.float32(1e-7)))[None, :]


def code_identity() -> dict:
    def git(*args):
        return subprocess.check_output(["git", *args], text=True).strip()
    if git("status", "--porcelain"):
        raise ValueError("commit the runner before scoring")
    return {"commit": git("rev-parse", "HEAD")}


def invocation() -> dict:
    return {"original_process_argv": sys.orig_argv, "executable": sys.executable,
            "working_directory": str(Path.cwd()), "python": sys.version}


def score_phase(args) -> None:
    """This command never downloads a model or contacts a service."""
    before_deadline()
    external_output(args.output)
    plan = read_json(args.plan)
    for key, expected in (("candidate_revision", MODEL_REVISION), ("candidate_sha256", MODEL_HASH),
                          ("f5_manifest_sha256", F5_HASH), ("protocol_commit", PROTOCOL)):
        if plan.get(key) != expected:
            raise ValueError("plan identity mismatch")
    if digest(args.manifest) != plan["manifest_sha256"] or digest(args.provenance) != plan["provenance_sha256"]:
        raise ValueError("manifest or provenance changed after freeze")
    manifest = read_json(args.manifest)
    validate_manifest(manifest, read_json(args.provenance), plan["manifest_sha256"])
    policy = None
    if args.phase == "heldout":
        if args.policy is None:
            raise ValueError("held-out scoring requires frozen development cutoffs")
        policy = read_json(args.policy)
        if policy.get("plan_sha256") != digest(args.plan):
            raise ValueError("policy belongs to another plan")
    identity = code_identity()
    if identity["commit"] != plan.get("runner_commit"):
        raise ValueError("runner changed after plan freeze")
    args.output.mkdir(exist_ok=False)
    receipt = {
        "started_at_utc": datetime.now(timezone.utc).isoformat(), "argv": sys.argv,
        "phase": args.phase, "plan_sha256": digest(args.plan), **identity,
        "policy_sha256": digest(args.policy) if args.policy else None,
        "condition": getattr(args, "condition", "direct"),
        **invocation(),
    }
    save_new(args.output/"started.json", receipt)
    current_clip, current_window = None, None

    def window_receipt(data):
        with (args.output/"windows.jsonl").open("a", encoding="utf8") as log:
            log.write(json.dumps(data, allow_nan=False)+"\n")

    try:
        # Asset checks happen after the receipt, before model construction.
        if digest(args.model) != MODEL_HASH:
            raise ValueError("candidate bytes do not match approved artifact")
        import onnxruntime as ort
        import psutil
        import soundfile as sf
        import librosa
        from api.bundle_analyzer import BundleAnalyzer
        from src.risk.aggregate import file_decision
        from src.preprocessing.windows import is_kept

        opts = ort.SessionOptions()
        opts.intra_op_num_threads = opts.inter_op_num_threads = 1
        start = time.perf_counter()
        session = ort.InferenceSession(str(args.model), sess_options=opts, providers=["CPUExecutionProvider"])
        candidate_load_s = time.perf_counter()-start
        start = time.perf_counter()
        f5 = BundleAnalyzer(str(args.bundle), F5_HASH, max_duration_s=60)
        f5_load_warmup_s = time.perf_counter()-start
        root = args.audio_root.resolve(strict=True)
        condition = receipt["condition"]
        if condition not in CONDITIONS:
            raise ValueError("unknown condition")
        phase_rows = [r for r in manifest["clips"] if r["split"] == args.phase]
        selected = [r for r in phase_rows if condition == "direct" or condition in r.get("variants", {})]
        if not selected or {r["label"] for r in selected} != {0, 1}:
            raise ValueError("a condition needs verified files for both classes")
        if condition == "matched_codec" and len(selected) != len(phase_rows):
            raise ValueError("codec condition must cover the same clips as the direct condition")
        results = []
        peak = psutil.Process().memory_info().rss
        for row in selected:
            before_deadline()
            current_clip, current_window = row["id"], None
            asset = row if condition == "direct" else row["variants"][condition]
            path = (root/asset["path"]).resolve(strict=True)
            if any(canonical(part) == k for part in path.parts for k in EXCLUDED):
                raise ValueError("audio path identifies an excluded source")
            if not path.is_relative_to(root) or digest(path) != asset["sha256"]:
                raise ValueError("audio escaped its root or changed")
            samples, rate = sf.read(path, dtype="float32", always_2d=False)
            if rate < 8000 or rate > 192000 or len(samples) > rate*60:
                raise ValueError("invalid sample rate or duration")
            width = int(rate*2)
            kept, candidate = [], []
            times_f5, times_new = [], []
            for offset in range(0, len(samples)-width+1, width):
                before_deadline()
                current_window = offset//width
                window = samples[offset:offset+width]
                start = time.perf_counter()
                prepared = f5._prepare(window, rate)
                kept_window = is_kept(prepared.speech_fraction, f5._profile)
                gate_s = time.perf_counter()-start
                if not kept_window:
                    times_f5.append(gate_s)
                    times_new.append(gate_s)
                    window_receipt({"id": current_clip, "window_index": current_window,
                                    "speech_fraction": float(prepared.speech_fraction), "kept": False,
                                    "f5": None, "candidate": None, "shared_gate_s": gate_s})
                    continue
                start = time.perf_counter()
                logit = f5._score_prepared(prepared.waveform)
                kept.append(float(f5._policy.calibration.transform(np.array([logit]))[0]))
                times_f5.append(gate_s + time.perf_counter()-start)
                start = time.perf_counter()
                mono = window.mean(axis=1) if window.ndim == 2 else window
                mono = librosa.resample(mono, orig_sr=rate, target_sr=16000) if rate != 16000 else mono
                batch = candidate_window(mono)
                logits = session.run(None, {"input_values": batch})[0]
                candidate.append(fake_score(logits))
                times_new.append(gate_s + time.perf_counter()-start)
                window_receipt({"id": current_clip, "window_index": current_window,
                                "speech_fraction": float(prepared.speech_fraction), "kept": True,
                                "f5_logit": float(logit), "f5": kept[-1], "candidate": candidate[-1],
                                "candidate_logits": np.asarray(logits, dtype=np.float64).tolist(),
                                "shared_gate_s": gate_s, "f5_window_s": times_f5[-1],
                                "candidate_window_s": times_new[-1]})
                peak = max(peak, psutil.Process().memory_info().rss)
            before_deadline()
            fscore = file_decision(kept, f5._policy).spoof_probability if kept else None
            cscore = float(np.mean(candidate)) if candidate else None
            result = {"id": row["id"], "label": row["label"], "speaker": row["speaker"],
                      "source": row["source"], "condition": condition, "f5": fscore,
                      "audio_sha256": asset["sha256"],
                      "candidate": cscore, "kept_windows": len(kept),
                      "f5_window_s": times_f5, "candidate_window_s": times_new,
                      "f5_lower": f5._policy.threshold-f5._policy.half_width,
                      "f5_upper": f5._policy.threshold+f5._policy.half_width}
            if policy:
                result["candidate_decision"] = decision(cscore, policy["lower"], policy["upper"])
            results.append(result)
            with (args.output/"scores.jsonl").open("a", encoding="utf8") as log:
                log.write(json.dumps(result, allow_nan=False)+"\n")
        before_deadline()
        save_new(args.output/"finished.json", {
            "finished_at_utc": datetime.now(timezone.utc).isoformat(),
            "scored": len(results), "peak_sampled_combined_rss_bytes": peak,
            "conditions_run": [condition],
            "required_conditions_missing": [c for c in CONDITIONS if c != condition],
            "overall_pilot_status": "condition scored; full pilot not completed",
            "phase_clips_without_this_condition": [r["id"] for r in phase_rows if r not in selected],
            "scores_sha256": digest(args.output/"scores.jsonl"),
            "windows_sha256": digest(args.output/"windows.jsonl") if (args.output/"windows.jsonl").exists() else None,
            "versions": {"onnxruntime": ort.__version__, "numpy": np.__version__, "python": sys.version},
            "platform": platform.platform(), "processor": platform.processor(),
            "candidate_load_s": candidate_load_s, "f5_load_and_warmup_s": f5_load_warmup_s,
            "timing_rule": "shared F5 preprocessing/speech-gate time charged to each detector; then each detector's own scoring time",
        })
    except Exception as exc:
        save_new(args.output/"failed.json", {
            "at_utc": datetime.now(timezone.utc).isoformat(), "error": type(exc).__name__, "message": str(exc),
            "clip_id": current_clip, "window_index": current_window})
        raise


def fit_phase(args) -> None:
    before_deadline()
    external_output(args.output)
    receipt = read_json(args.development/"started.json")
    done = read_json(args.development/"finished.json")
    if (receipt["phase"] != "development" or receipt.get("condition") != "direct"
            or receipt["plan_sha256"] != digest(args.plan)):
        raise ValueError("cutoffs require the matching development run")
    plan = read_json(args.plan)
    if receipt["commit"] != plan["runner_commit"] or code_identity()["commit"] != plan["runner_commit"]:
        raise ValueError("runner changed before policy freeze")
    source = args.development/"scores.jsonl"
    if digest(source) != done["scores_sha256"]:
        raise ValueError("development scores changed")
    rows = [json.loads(line) for line in source.read_text().splitlines()]
    if len(rows) != 200:
        raise ValueError("incomplete development scoring")
    bounds = {(r["f5_lower"], r["f5_upper"]) for r in rows}
    if len(bounds) != 1:
        raise ValueError("mixed F5 policies")
    lo, hi = bounds.pop()
    policy = fit_cutoffs([r["label"] for r in rows], [r["candidate"] for r in rows],
                         [r["f5"] for r in rows], lo, hi)
    before_deadline()
    save_new(args.output, {**policy, "created_at_utc": datetime.now(timezone.utc).isoformat(),
                          "plan_sha256": digest(args.plan), "development_sha256": digest(source),
                          "runner_commit": plan["runner_commit"]})


def describe_results(rows: list[dict], policy: dict) -> dict:
    """Descriptive metrics on paired scored clips. No hypothesis test or deployment decision."""
    from src.evaluation.metrics import eer, roc_auc

    if not rows or len({r["id"] for r in rows}) != len(rows):
        raise ValueError("empty or duplicate result IDs")
    labels = [r["label"] for r in rows]
    bounds = {(r["f5_lower"], r["f5_upper"]) for r in rows}
    if len(bounds) != 1:
        raise ValueError("mixed baseline policies")
    lo, hi = bounds.pop()
    output = {"clips": len(rows), "interpretation": "exploratory; no hypothesis tested"}
    for model, lower, upper in (("f5", lo, hi), ("candidate", policy["lower"], policy["upper"])):
        scores = [r[model] for r in rows]
        c = counts(labels, scores, lower, upper)
        matrix = c["matrix"]
        real, fake = labels.count(0), labels.count(1)
        answered = sum(sum(r[:2]) for r in matrix)
        precision_den = matrix[0][1] + matrix[1][1]
        precision = matrix[1][1]/precision_den if precision_den else None
        recall = matrix[1][1]/fake
        f1_den = 2*matrix[1][1] + matrix[0][1] + (fake-matrix[1][1])
        common = [i for i in range(len(rows)) if rows[i]["f5"] is not None and rows[i]["candidate"] is not None]
        y = [labels[i] for i in common]
        s = [scores[i] for i in common]
        duration = [v for r in rows for v in r.get(model+"_window_s", [])]
        output[model] = {
            **c, "coverage": answered/len(rows), "deferral": c["deferred"]/len(rows),
            "deferral_real": (matrix[0][2]+matrix[0][3])/real,
            "deferral_fake": (matrix[1][2]+matrix[1][3])/fake,
            "synthetic_recall_all_fake": recall, "real_false_alarm_rate": matrix[0][1]/real,
            "precision_synthetic": precision,
            "f1_with_deferred_fake_counted_as_undetected": 2*matrix[1][1]/f1_den if f1_den else None,
            "correct_fraction_all": (matrix[0][0]+matrix[1][1])/len(rows),
            "answered_accuracy": (matrix[0][0]+matrix[1][1])/answered if answered else None,
            "eer_common_scored": eer(y, s)[0] if set(y) == {0, 1} else None,
            "roc_auc_common_scored": roc_auc(y, s) if set(y) == {0, 1} else None,
            "common_scored_clips": len(common),
            "latency_window_s_p50": float(np.percentile(duration, 50)) if duration else None,
            "latency_window_s_p95": float(np.percentile(duration, 95)) if duration else None,
        }
    return output


def paired_source_intervals(rows: list[dict], policy: dict, *, resamples: int = 2000, seed: int = 76) -> dict:
    """Descriptive paired cluster intervals. Merge source-sharing speakers into components."""
    if resamples < 100:
        raise ValueError("at least 100 bootstrap resamples")
    parent = list(range(len(rows)))

    def find(i):
        while i != parent[i]:
            parent[i] = parent[parent[i]]
            i = parent[i]
        return i

    seen = {}
    for i, row in enumerate(rows):
        for kind in ("speaker", "source"):
            key = kind, row[kind]
            if key in seen:
                parent[find(i)] = find(seen[key])
            seen[key] = i
    clusters = {}
    for i in range(len(rows)):
        clusters.setdefault(find(i), []).append(i)
    values = list(clusters.values())
    if len(values) < 2:
        raise ValueError("at least two independent source/speaker components required")
    rng = np.random.default_rng(seed)
    intervals = {"synthetic_recall_delta": [], "real_false_alarm_delta": [], "deferral_delta": []}
    skipped = 0
    for _ in range(resamples):
        chosen = [i for j in rng.integers(0, len(values), size=len(values)) for i in values[j]]
        sample = [rows[i] for i in chosen]
        labels = [r["label"] for r in sample]
        if set(labels) != {0, 1}:
            skipped += 1
            continue
        lo, hi = sample[0]["f5_lower"], sample[0]["f5_upper"]
        a = counts(labels, [r["f5"] for r in sample], lo, hi)
        b = counts(labels, [r["candidate"] for r in sample], policy["lower"], policy["upper"])
        intervals["synthetic_recall_delta"].append((b["detected"]-a["detected"])/labels.count(1))
        intervals["real_false_alarm_delta"].append((b["false_alarm"]-a["false_alarm"])/labels.count(0))
        intervals["deferral_delta"].append((b["deferred"]-a["deferred"])/len(sample))
    if not intervals["deferral_delta"]:
        raise ValueError("no valid two-class bootstrap draws")
    return {"components": len(values), "seed": seed, "requested_resamples": resamples,
            "skipped_one_class_resamples": skipped,
            "candidate_minus_f5_95pct": {
                key: np.percentile(v, [2.5, 97.5]).tolist() for key, v in intervals.items()}}


def report_phase(args) -> None:
    external_output(args.output)
    policy = read_json(args.policy)
    folders = args.heldout if isinstance(args.heldout, list) else [args.heldout]
    summary = {"conditions": {}}
    for folder in folders:
        receipt = read_json(folder/"started.json")
        done = read_json(folder/"finished.json")
        if (receipt["phase"] != "heldout" or receipt["policy_sha256"] != digest(args.policy)
                or receipt["plan_sha256"] != policy["plan_sha256"]
                or receipt.get("commit") != policy.get("runner_commit")):
            raise ValueError("held-out receipt and frozen policy mismatch")
        path = folder/"scores.jsonl"
        if digest(path) != done["scores_sha256"]:
            raise ValueError("held-out scores changed")
        condition = receipt["condition"]
        if condition not in CONDITIONS or condition in summary["conditions"]:
            raise ValueError("unknown or repeated condition")
        if datetime.fromisoformat(done["finished_at_utc"]) >= DEADLINE:
            raise ValueError("held-out results were not ready by the D76 deadline")
        rows = [json.loads(line) for line in path.read_text().splitlines()]
        if any(r["condition"] != condition for r in rows):
            raise ValueError("mixed condition results")
        if condition != "physical_replay" and len(rows) != 200:
            raise ValueError("incomplete condition scoring")
        metrics = describe_results(rows, policy)
        metrics["paired_intervals"] = paired_source_intervals(rows, policy)
        metrics["peak_sampled_combined_rss_bytes"] = done["peak_sampled_combined_rss_bytes"]
        summary["conditions"][condition] = metrics
    missing = [c for c in CONDITIONS if c not in summary["conditions"]]
    summary["required_conditions_missing"] = missing
    summary["overall_pilot_status"] = "not completed" if missing else "results ready for review"
    save_new(args.output, summary)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="command", required=True)
    prepare = sub.add_parser("freeze")
    for name in ("manifest", "provenance", "approvals", "output"):
        prepare.add_argument("--"+name, type=Path, required=True)
    score = sub.add_parser("score")
    score.add_argument("--phase", choices=("development", "heldout"), required=True)
    score.add_argument("--condition", choices=CONDITIONS, default="direct")
    for name in ("plan", "manifest", "provenance", "model", "bundle", "audio-root", "output"):
        score.add_argument("--"+name, type=Path, required=True)
    score.add_argument("--policy", type=Path)
    fit = sub.add_parser("fit")
    for name in ("plan", "development", "output"):
        fit.add_argument("--"+name, type=Path, required=True)
    report = sub.add_parser("report")
    report.add_argument("--heldout", type=Path, nargs="+", required=True)
    for name in ("policy", "output"):
        report.add_argument("--"+name, type=Path, required=True)
    args = parser.parse_args()
    if args.command == "freeze":
        make_plan(args.manifest, args.provenance, args.output, args.approvals)
    elif args.command == "score":
        score_phase(args)
    elif args.command == "fit":
        fit_phase(args)
    else:
        report_phase(args)


if __name__ == "__main__":
    main()
