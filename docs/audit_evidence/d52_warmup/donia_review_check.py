"""Independent D52 evidence check (Donia's review, Entry 231). Standard library only.

Usage: python -I d52_review_check.py <folder with d52-call-plan.json and d52-report.json>
Recomputes membership, verdicts and counts without importing the repository's code.
Read-only: it never writes or changes a file.
"""
import hashlib
import json
import random
import sys
from collections import Counter
from pathlib import Path

EXPECTED = {
    "d52-report.json": "810d7d6f832bf68c14d8b35da043a1fed7a2c8e586e9ece51ba143ffc62c41e5",
    "d52-call-plan.json": "3fc1e898a30eb34b5f1cde9f2354fecc00b3fa463b2cb4902e15135c8a9d79a9",
}
README = {"threshold": 0.6333105553100875, "half_width": 0.3636377690579665}
problems = []


def check(ok, message):
    print(("PASS " if ok else "FAIL ") + message)
    if not ok:
        problems.append(message)


def band(score, threshold, half_width):
    # D12 rule, written out here on purpose (not imported from src/risk/decisions.py).
    if score >= threshold + half_width:
        return "synthetic"
    if score < threshold - half_width:
        return "authentic"
    return "uncertain"


folder = Path(sys.argv[1])
raw = {name: (folder / name).read_bytes() for name in EXPECTED}
for name, digest in EXPECTED.items():
    check(hashlib.sha256(raw[name]).hexdigest() == digest, f"{name} SHA-256 equals the README value")
plan = json.loads(raw["d52-call-plan.json"])
report = json.loads(raw["d52-report.json"])

print("\n== Plan (membership and grouping)")
print("plan keys:", sorted(plan))
print("python_version in plan:", plan.get("python_version"), "| code_commit:", plan.get("code_commit"))
check(plan.get("split") == "val-B" and plan.get("seed") == 2026 and plan.get("slots_per_call") == 15
      and plan.get("replacement") is False, "split val-B, seed 2026, 15 slots, no replacement")
clips = plan["clips"]
print("clip row fields:", sorted(clips[0]))
by_path = {row["path"]: row for row in clips}
check(len(by_path) == len(clips), f"{len(clips)} clip rows, no duplicate path")
check(all(row.get("split") == "val-B" for row in clips), "every clip row is val-B")
used = []
for label in ("REAL", "FAKE"):
    group = plan["plans"][label]
    calls, leftovers = group["calls"], group["leftovers"]
    check(all(len(call) == 15 for call in calls), f"{label}: {len(calls)} calls, each exactly 15 clips")
    members = [path for call in calls for path in call]
    used += members
    check(all(by_path[path]["label"] == label for path in members), f"{label}: every member clip has label {label}")
    pool = sorted(row["path"] for row in clips if row["label"] == label)
    random.Random(2026).shuffle(pool)
    complete = len(pool) // 15 * 15
    replay = [pool[i:i + 15] for i in range(0, complete, 15)]
    check(replay == [list(c) for c in calls] and pool[complete:] == list(leftovers),
          f"{label}: membership reproduced from the clip list with seed 2026 ({len(leftovers)} leftovers)")
check(len(used) == len(set(used)), f"{len(used)} planned clips, none used twice")
group_field = next((f for f in ("group", "speaker", "speaker_id", "group_id") if f in clips[0]), None)
if group_field:
    for label in ("REAL", "FAKE"):
        per_call = [len({by_path[p][group_field] for p in call}) for call in plan["plans"][label]["calls"]]
        print(f"{label}: distinct '{group_field}' values per call: min {min(per_call)}, max {max(per_call)}")
else:
    print("no group/speaker field found in clip rows: grouping not checkable from the plan")

print("\n== Report (denominators and verdicts)")
print("report keys:", sorted(report))
t, h = report["threshold"], report["half_width"]
check(t == README["threshold"] and h == README["half_width"], f"threshold {t} and half-width {h} equal the README")
print("accuracy_denominator:", report.get("accuracy_denominator"))
print("unreached_rule:", report.get("unreached_rule"))
print("leftover_counts:", report.get("leftover_counts"))
check(report.get("call_plan_sha256") == EXPECTED["d52-call-plan.json"], "report is bound to this plan's SHA-256")
records = report["calls"]
expected_ids = [f"{label}-{i:04d}" for label in plan["plans"] for i in range(len(plan["plans"][label]["calls"]))]
ids = [r["call_id"] for r in records]
check(len(ids) == len(set(ids)) and sorted(ids) == sorted(expected_ids),
      f"{len(records)} report calls match the plan's calls one to one")
for index, summary in enumerate(report["checkpoints"]):
    kept = summary["kept_windows"]
    rows = [r for r in records if r["checkpoints"][index]["reached"]]
    counts = Counter()
    real_max, fake_min = -1.0, 2.0
    fake_uncertain = []
    no_speech = 0
    for r in rows:
        cp = r["checkpoints"][index]
        pred = band(cp["mean_p"], t, h)
        if pred != cp["prediction"]:
            check(False, f"{r['call_id']} at {kept}: stored verdict differs from the recomputed one")
        counts[(r["label"], pred)] += 1
        no_speech += cp["elapsed_windows"] != kept
        if r["label"] == "REAL":
            real_max = max(real_max, cp["mean_p"])
        else:
            fake_min = min(fake_min, cp["mean_p"])
            if pred == "uncertain":
                fake_uncertain.append(cp["mean_p"])
    correct = counts[("REAL", "authentic")] + counts[("FAKE", "synthetic")]
    print(f"\n-- {kept} kept windows: reached {len(rows)}/{len(records)}; unreached {len(records) - len(rows)}")
    print("   REAL (auth, synth, unc):", tuple(counts[("REAL", p)] for p in ("authentic", "synthetic", "uncertain")))
    print("   FAKE (auth, synth, unc):", tuple(counts[("FAKE", p)] for p in ("authentic", "synthetic", "uncertain")))
    print(f"   correct {correct}/{len(rows)} = {correct / len(rows):.4%}; calls with a no-speech slot before the checkpoint: {no_speech}")
    print(f"   max REAL mean_p {real_max:.4f} | min FAKE mean_p {fake_min:.4f} | threshold {t:.4f} "
          f"| band [{t - h:.4f}, {t + h:.4f})")
    if fake_uncertain:
        print(f"   FAKE uncertain mean_p range: {min(fake_uncertain):.4f} – {max(fake_uncertain):.4f}")
    check(summary["reached"] == len(rows) and summary["correct_verdicts"] == correct,
          f"{kept}: stored reached/correct equal the recomputed ones")
    if rows:
        check(abs(summary["verdict_accuracy_among_reached"] - correct / len(rows)) < 1e-12,
              f"{kept}: stored accuracy = correct / reached (uncertain counted as incorrect)")

print("\nRESULT:", "all checks passed" if not problems else f"{len(problems)} check(s) FAILED")
