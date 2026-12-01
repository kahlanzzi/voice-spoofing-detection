# Stage 11 — FoR internal test (once)

| | |
|---|---|
| **Stage** | 11 — FoR internal test, the one test-split run |
| **Owner** | Donia Mabrouk (D26, Part C) |
| **Reviewer(s)** | Khalil Dridi (Protocol v1.0 §7 reviewer); D32 teach-back: Khalil (required), Iheb and Malak (consumers: Stage 12 integration, Stage 14) |
| **Status** | Accepted — D32 teach-back: Khalil (required), Iheb and Malak, face to face, 2026-11-10; Donia attended as author, correcting only; no corrections to the brief; confirmed by approval of the closeout PR |
| **Date** | 2026-11-10 |
| **Related PRs** | #62 (D41 storage), #67 and #112 (D46), #68 (runner), #114 (report, D57), #116 (D56, ordering gate), #117 (D58), #115 (notebook 06), #118 (evidence and results) |
| **v2 run (§9)** | Accepted — D32 teach-back: Khalil (required), Iheb and Malak (consumers: F5 swap, Stage 14), face to face, 2026-12-01; Donia attended as author, correcting only; no corrections to §9; confirmed by approval of the closeout PR. Related PRs: #142 (v2 runner), #148 (v2 report), #158 (notebook 09), #187 (test gate), #192 (risk-v2; the run commit), #194 (evidence and results) |

Sections 1–8 are the v1 run (accepted, unchanged). Section 9 is the v2 model set's own run (D48 (7)).

## 1. In one paragraph

Stage 11 measures the finished v1 system on the FoR **test** split, which no earlier stage touched,
and it does so exactly once (D31). Four models are scored on the same 2,658 clips: the MFCC/SVM
baseline `baseline-v1` and the three CNN seeds, with the bundle-seed CNN (seed 0) also passed
through the frozen risk policy `risk-v1` from Stage 10. The run is guarded in code: a registry
claim before the first test read, a second claim refused, every input checked against committed
hashes, and the per-clip outputs stored so that every later number (Stage 14, Stage 16) comes from
these files without a second test run. All reporting rules were fixed before the run (D57). The
result is an **in-domain** measurement: both models separate FoR's test clips almost perfectly, so
the pre-registered comparisons H1 and H5 are not supported. What this says about generalization is
the job of the DEEP-VOICE run (Stage 13, H2), not of this stage.

## 2. Inputs → outputs

| | What | From / to | Path |
|---|---|---|---|
| In | CNN seeds 0–2 (`cnn-v1`), `baseline-v1` (D41 hash `42cc4d53…`), `risk-v1` | Stages 7–10 (Donia) | Drive `checkpoints/…`; hashes in `docs/audit_evidence/stage{7_baseline,8_cnn,10_risk}/` |
| In | F2 manifest (test split: 1,320 REAL, 1,139 FAKE_mp3, 199 FAKE_other), F3 profile | Stages 5–6 (Malak) | `data/manifests/for2sec_frozen_manifest.csv`, `configs/preprocessing.yaml` |
| In | D58 MFCC reference (Stage 7's val-A/val-B MFCC rebuilt on a CPU runtime, byte-equal to Stage 7) | this stage, Entry 159 | Drive `processed/metadata/stage11/mfcc_reference/` |
| Out | Per-clip scores, 4 models × 2,658 rows (clip ID, label, D14 group, raw score; `p` and prediction where applicable) | Stage 14 (Malak), Stage 16 (Khalil), via D41 | Drive `processed/metadata/stage11/run/runner/clip_scores/` (bound by `run_report.json`) |
| Out | Registry with the one `stage11_test` claim, run evidence, metrics report | Reviewers, Stage 19 report | `docs/audit_evidence/run_registry.jsonl`, `docs/audit_evidence/stage11_run/` |
| Out | Results | Stage 12 (F4), Stage 19 | [results/stage11_for_test.md](../results/stage11_for_test.md) |

## 3. How it works, step by step

```mermaid
flowchart LR
  G["gates: env, caches,<br/>rehearsal (val-A/B)"] --> C["claim in registry<br/>(no audio read)"]
  C --> F["Drive flush + remount<br/>claim verified"]
  F --> S["score: features ×2,<br/>4 models ×2, CPU"]
  S --> R["report from stored<br/>files only (D57)"]
  R --> E["export, remount,<br/>re-verify"]
```

1. **Storage and registry first** (D41, PR #62): a per-clip file format and an append-only,
   hash-chained registry keyed by (dataset, split, purpose, model set); a second `stage11_test`
   claim for the same model set is refused in code ([clip_scores.md](../clip_scores.md),
   [evaluation_harness.md](../evaluation_harness.md) "Run registry").
2. **The run procedure** (D46, PRs #67/#112): T4 runtime, CPU scoring, an asserted environment, a
   reproduction gate on the caches, test features in memory only, a durable claim on Drive, and a
   pre-declared rerun rule.
3. **The runner** (PR #68, [stage11_run.md](../stage11_run.md)): `rehearse` (validation dry run with
   known answers), `claim` (all checks, then the registry claim, no audio) and `score` (once-only
   marker, checks again, features and scores computed twice and compared byte for byte, per-clip
   files, `complete`).
4. **The report** (PR #114, [stage11_report.md](../stage11_report.md)): integrity checks on the
   stored files, then D4 metrics, CIs, H1, H5 and seed rows, under the conventions D57 fixed before
   any result.
5. **Ordering gate** (D48 (6)): the v2 design, including D56 (RawBoost algorithm 1, PR #116), was
   approved before the claim, so no test result can shape model v2.
6. **The dry run found a real problem** (Entry 159): the T4 MFCC cache was not byte-equal to Stage
   7's. A validation-only diagnostic showed each cache reproduces only on the processor it was built
   on (Stage 7 on a CPU runtime without AVX-512, Stages 8 and 10 on the T4 with AVX-512). **D58**
   (PR #117) keeps the exact log-Mel gate and checks the baseline's MFCC against a CPU-built
   reference within a fixed tolerance, plus identical baseline decisions on validation. The runtime
   version is pinned to Colab 2026.10.
7. **Notebook 06** (PR #115): a `dry_run` mode that stops before the claim and an `official` mode;
   the runner writes straight to Drive so the once-only marker survives a crash. The second dry run
   passed.
8. **The official run** (2026-11-10, Entry 161): rehearsal passed, claim, flush and remount, score
   (≈ 3 minutes), report, export verified after a remount. Two incidents happened after the run's
   own writes (an interrupted output loop; an export resumed after a rebound name) and are recorded
   in Entry 161; neither touched scoring or test access.
9. **Results PR** (#118): evidence committed byte for byte; the report reproduced byte for byte from
   the stored files on the run's platform.

## 4. Key decisions and why

- **D31** — the test split is evaluated once, enforced by a registry: a result seen twice can be
  chosen; one run cannot.
- **D41 / D45** — store per-clip clean scores for all four models (`p` and prediction for the
  bundle seed and the baseline's D29 decision only): Stage 14 and 16 reuse them, no second clean pass.
- **D46** — claim before the first test read, durable on Drive, no rerun after the claim: reading
  test audio is test access.
- **D57** — reporting conventions fixed before the run (H5 on forced-binary recall, H1 as a paired
  EER difference, which metrics get CIs): no result could choose them.
- **D58** — exact log-Mel gate, tolerance gate for the baseline MFCC: the bytes are bound to the
  processor; the primary CNN keeps its byte-exact gate.
- **D29** — the baseline gets its own val-B EER threshold, forced binary only: a fair comparison
  without giving the evaluation-only baseline a policy.

## 5. Evidence

All from `docs/audit_evidence/stage11_run/` and [results/stage11_for_test.md](../results/stage11_for_test.md)
(Entry 161). **Test results, in-domain.**

- [verified] Run `d5306a55a77d4e9c85d237d959e3dbae`, commit `8219562`, Colab T4 runtime 2026.10
  (Python 3.13.16, torch 2.11.0+cu130), CPU scoring, batch 256, two passes — `run_report.json`,
  `stage11_export_manifest.json`.
- [verified] Registry: 2 lines (`started`, `completed`), hash chain intact, SHA-256 `b0133fc8…`
  — `run_registry.jsonl`, README "Binding". Report: 84 of 84 integrity checks — `metrics_report.json`.
- [verified] D58 gate on the run's T4: MFCC val-A within tolerance (max |Δ| 7.6e-6); baseline D29
  decisions from T4 and reference MFCC identical on val-A and val-B (max |Δ score| 4.7e-7 and 4.4e-7;
  one val-B clip within that distance of the threshold, still the same decision) — `rehearsal/rehearsal_report.json`.
- [verified] **H1 not supported:** EER baseline 0.0015, bundle CNN 0.00076; d = 0.00074, 95% CI
  [−0.0022, 0.0022] — `metrics_report.json` `hypotheses.H1`.
- [verified] **H5 not supported:** forced-binary recall 1.0 on FAKE_mp3 (1,139/1,139) and FAKE_other
  (199/199); d = 0 exactly, CI collapsed at 0 — `hypotheses.H5`.
- [verified] Forced binary: baseline 0 FP / 5 FN (4 FAKE_mp3, 1 FAKE_other); bundle CNN 3 FP / 0 FN
  (FPR 0.0023, CI [0, 0.0053]) — `models.*.forced_binary`, `ci`.
- [verified] Three-way (bundle CNN, `risk-v1`): bonafide 1,314 authentic / 0 synthetic / 6 uncertain;
  spoof 0 / 1,071 / 267; deferral 10.3% overall, 0.45% of REAL, 20.0% of spoof; no error on the
  2,385 non-deferred clips (1,071 TP, 1,314 TN, 0 FP, 0 FN) — `models.cnn-v1-seed0.three_way`.
- [verified] Seeds (score level): EER 0.00076 / 0.00149 / 0.00152, mean 0.0013 ± 0.0004 (sample SD);
  ROC-AUC ≥ 0.99996 for every seed — `seeds`.
- [verified] Reproduction from stored files only: byte-identical report on the run's platform;
  locally (Windows, Python 3.14) the exact `p` re-derivation differs by ≤ 1 ulp on 69 clips — Entry 161.

## 6. Limitations

- [doc] **In-domain only.** FoR test clips come from the same corpus, TTS systems and pipeline as
  train. Near-perfect numbers here are an upper bound, not an estimate of real-world or external
  behaviour (that is H2, Stage 13).
- [inference] **Ceiling effects make H1 and H5 weak tests.** With EERs of one or two clips and
  recall at 1.0, the CIs are wide (H1) or collapsed (H5). "Not supported" means "not shown", not
  "the CNN is no better" or "no MP3 reliance" (harness Step 4; 199 FAKE_other clips, threat model T5).
- [doc] **Other shortcuts are not tested here.** Bandwidth (H6, Stage 14), pauses (H7, Stage 16) and
  loudness (D43, Stage 16) are tested later from these stored files.
- [verified] **Asymmetric deferral.** The band defers 20% of fakes but 0.45% of genuine clips, as on
  val-B (Entry 94): one fake in five goes to MEDIUM instead of HIGH. Nothing changes because of it
  (D57, Protocol §12); Stage 18 must make "uncertain" clear to the analyst.
- [doc] **Baseline features are T4 MFCC** (D58 (5)): they differ from a CPU computation at float
  precision; validation decisions were identical, test clips near the threshold cannot be checked.
- [verified] **Each test clip is its own D14 group** (2,658 groups), so the cluster bootstrap is a
  row bootstrap here; the report is byte-reproducible only on the run's platform (Entry 161 open item).

## 7. Questions the professor may ask

1. **Q:** Why run the test split only once, and how is that enforced?
   **A:** If we could run it several times, we could keep the best run, and the test would stop
   being independent. D31 makes it once: an append-only, hash-chained registry gets a `started`
   record before any test audio is read, and the code refuses a second claim for the same model set
   and purpose. The registry is committed (`b0133fc8…`, 2 lines).
2. **Q:** H1 is "not supported". Is the CNN not better than the baseline?
   **A:** On FoR test, both are near-perfect: EER 0.15% vs 0.08%, about one or two clips. The CNN's
   EER is lower, but the paired 95% CI of the difference is [−0.22%, 0.22%] and includes 0, so the
   data cannot show a difference. It is a ceiling effect of in-domain data, not evidence that they
   are equal. The comparison that matters more is external (Stage 13).
3. **Q:** What did H5 test and what does the result mean?
   **A:** Whether the CNN relies on MP3 traces: 85% of FoR fakes have an MP3 step and REAL clips
   none (D16). If it did, its recall on FAKE_other (no MP3) would be clearly lower. Both recalls are
   1.0, so no gap. That rules out the strongest form of the shortcut at the decision level on FoR;
   with 199 clips at the ceiling it cannot rule out subtler reliance.
4. **Q:** Why is H5 measured on forced-binary recall and not on the non-deferred clips?
   **A:** D57 (5), fixed before the run: the band defers different shares of each subgroup, so
   non-deferred recalls would have denominators chosen by the model itself. Forced binary uses the
   whole subgroup. The non-deferred recall is still reported (1.0 for both).
5. **Q:** Why does the system defer 20% of fakes but almost no genuine recordings?
   **A:** The band was fitted on val-B to defer at most 10% overall (Protocol §6). The threshold sits
   just above almost all genuine scores, and the band's upper edge is p ≥ 0.997, so fakes with p between
   0.633 and 0.997 become "uncertain". Genuine clips are rarely in the band. For fraud prevention
   that errs on the safe side: no genuine caller was called synthetic; some fakes need review.
6. **Q:** The dry run failed. Why was changing the gate (D58) allowed, and why is it not post-hoc?
   **A:** The dry run reads validation data only; no test result existed. The failure was a
   provenance problem (bytes depend on the processor), not a result. D58 was proposed, approved by
   all four and merged before the claim, with its tolerance fixed before the difference was
   computed. A change after a test result would need a decision and be labelled exploratory.
7. **Q:** Why score on CPU when the runtime has a GPU?
   **A:** The risk policy was fitted on CPU logits (Stage 10), so test `p` and decisions use the
   same computation, and CPU inference is deterministic: features and scores were computed twice
   and had to be byte-identical. The T4 runtime is required only because its processor reproduces
   Stage 8's log-Mel bytes.
8. **Q:** What happened when the cell showed `KeyboardInterrupt`, and why is the run still valid?
   **A:** The laptop slept, a key was pressed in the tab, and the notebook's output loop stopped. The
   runner is a separate process and had already written everything and recorded `completed`
   (16:21:50 UTC). A read-only check confirmed it; the post-score assertions then passed; no second
   `score` was attempted. Recorded in Entry 161.
9. **Q:** How do we know the published numbers are what the code computes?
   **A:** The report reads only the stored files and checks 84 integrity conditions first. Rebuilt
   from those files on the run's platform, `metrics_report.json` and `.md` are byte-identical to
   the stored ones. Locally on Windows the exact `p` re-derivation differs by 1 ulp on 69 clips (no
   decision change), the same processor effect as D58.
10. **Q:** What does Stage 11 hand to the next stages?
    **A:** Stage 12 freezes `risk-v1`, the bundle-seed checkpoint and F3 as ModelBundle v1 (F4);
    nothing in them changes because of these results. Stages 14 and 16 read the stored per-clip
    scores (D41, D43), and Stage 13 runs the same models once on DEEP-VOICE.

## 8. How to verify or re-run it

Tests (synthetic, no data): `python -m pytest -q tests/evaluation/test_stage11_run.py
tests/evaluation/test_stage11_report.py tests/governance/test_notebook_06_stage11.py`. Check the
committed evidence (prints `True` on every line):

```python
import hashlib, json
from pathlib import Path
d = Path("docs/audit_evidence/stage11_run"); h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
man = json.loads((d / "stage11_export_manifest.json").read_bytes())
local = {"run/runner/" + n: d / n for n in ("claim.json", "environment.json", "environment_score.json",
         "pip_freeze.txt", "scoring_started.json", "run_report.json")}
local |= {"run/metrics_report.json": d / "metrics_report.json", "run/metrics_report.md": Path("docs/results/stage11_for_test.md"),
          "run/rehearsal/rehearsal_report.json": d / "rehearsal/rehearsal_report.json"}
for f in man["files"]:
    key = f["path"].split("stage11/", 1)[1]
    if key in local: print(key, h(local[key]) == f["sha256"])
reg = Path("docs/audit_evidence/run_registry.jsonl")
lines = reg.read_bytes().splitlines(keepends=True)
print("registry", h(reg) == man["registry"]["sha256"] and len(lines) == 2,
      json.loads(lines[1])["prev_sha256"] == hashlib.sha256(lines[0]).hexdigest())
m = json.loads((d / "metrics_report.json").read_bytes())
print("checks", len(m["checks"]) == 84 and all(c["passed"] for c in m["checks"].values()))
print("H1/H5", m["hypotheses"]["H1"]["outcome"] == m["hypotheses"]["H5"]["outcome"] == "not supported")
```

The run itself cannot be repeated (D31). The report can be recomputed from the stored files with
`python -m src.evaluation.stage11_report` (command in the evidence README); byte-identical output
needs the run's platform (Colab T4, runtime 2026.10).

## 9. Model v2 run (Track V V4, D48 (7))

### 9.1 In one paragraph

Model v2 (D48–D50) gets its own single FoR test run: the same split, the same 2,658 clips and the
same guards as v1, but its own `stage11_test` claim for the v2 model set (D48 (7), Protocol §7
addendum). The set is the three seeds of the selected candidate `crnn` (D49), with the bundle seed
(seed 1) also passed through its own risk policy `risk-v2`. The run was pre-registered before the v1
claim (D48 (6)) and took place after v2 selection and risk-v2 and before F5, so no test number could
choose the architecture, the seed, the threshold or the deployed model (D48 (5): once F5 is
verified, v2 is deployed whatever its results). **No hypothesis is tested here** (Donia, option A,
2026-11-17, before any v2 result; Entry 197): H1 and H5 are v1 hypotheses, and v2 is compared with
v1 only in H8 (Stage 13) and H9 (Stage 14). Like v1, the result is in-domain and near the ceiling.

### 9.2 Inputs → outputs

| | What | From / to | Path |
|---|---|---|---|
| In | `crnn` seeds 0–2 (`checkpoint_sha256`, bundle seed 1 `682c445a…`), selection M per seed | V3 search (Track V, Entry 240) | Drive `checkpoints/v2_search/…`; `docs/audit_evidence/v2_search/` |
| In | `risk-v2` (`acd9ed07…`: threshold 0.56916, half-width 0.42882) | V4 risk-v2, notebook 10 (Entry 245) | `docs/audit_evidence/v2_risk/risk_policy.json` |
| In | F2 manifest (test split), F3 profile, condition set S, the committed 2-line v1 registry | Stages 5–6 (Malak), D50, §1–8 | as §2; `docs/audit_evidence/run_registry.jsonl` |
| Out | Per-clip scores, 3 models × 2,658 rows (`p` and prediction for seed 1 only, D45) | Stage 14 (Malak), third model set (D48 (8)) | Drive `processed/metadata/stage11_v2/run/runner/clip_scores/` (bound by `run_report.json`) |
| Out | Registry lines 3–4 (`started`, `completed`), run evidence, metrics report | Reviewers; the F5 evidence reader; Stage 19 | `docs/audit_evidence/run_registry.jsonl` (4 lines), `docs/audit_evidence/stage11_v2_run/` |
| Out | Results | F5 (D66 condition 2), Stage 19 | [results/stage11_v2_for_test.md](../results/stage11_v2_for_test.md) |

### 9.3 How it works, step by step

1. **Runner for the v2 set** (PR #142, Entry 190): `src/evaluation/stage11_v2_run.py`, the same
   `rehearse` / `claim` / `score` steps as v1 for `<winner>-v2-seed0..2`, reusing the v1 runner. A
   pre-claim check `registry.v1_pair_only` refuses the claim unless the registry holds exactly the
   v1 pair.
2. **Report code fixed before any v2 result** (PR #148, Entry 197): `src/evaluation/stage11_v2_report.py`
   applies D57 as written to the v2 set (option A): no baseline row, no H1/H5, CIs for the bundle
   seed only; integrity checks bind the run to the v2 search and risk-v2 evidence before any metric.
3. **Notebook 09** (PR #158; test gate #187): dry run, then official, as notebook 06; the full test
   suite runs before the claim (2,787 tests, 0 failures, errors or skips).
4. **Order (D48 (7), D66 condition 2):** search and selection (val-A only) → risk-v2 (val-B, bundle
   seed only) merged in #192 → the run at that merge commit (`534935f`) → F5 built from `main`
   holding the results (#194).
5. **The run** (Tue 1 Dec, Entry 248): dry run passed and stopped at its guard; official run:
   rehearsal passed (report byte-identical to the dry run's), claim 17:03:06 UTC, claim verified after
   a remount, scoring 17:03:32 → `completed` 17:06:34 UTC, report, export verified after a remount
   (18 files). No incident.
6. **Results PR** (#194, Entry 248): evidence committed byte for byte, re-hashed by a second person,
   merged by Iheb.

### 9.4 Key decisions and why

- **D48 (7)** — v2 gets its own claim, all three seeds stored: the D31 registry is keyed by model
  set, so one run per set stays one run; without it v2 would have no clean test score for Stage 14.
- **D48 (6)** — the v2 design was fixed and merged before the v1 claim: no FoR test result (v1 or
  v2) could shape v2.
- **D48 (5)** — the deployed model was fixed in advance (v2 once F5 is verified): the test cannot be
  used to pick the model that ships.
- **D57, option A** — the same reporting rules, no hypothesis: H1 and H5 are v1's; the v1–v2
  comparison is pre-registered as H8 and H9, so adding one here would be a new, unplanned analysis.
- **D45** — calibrated `p` and decisions for the bundle seed only: only it has a policy.
- **D49** — `crnn` won on the selection metric M (mean val-A EER over S), not on test data.

### 9.5 Evidence

All from `docs/audit_evidence/stage11_v2_run/` and [results/stage11_v2_for_test.md](../results/stage11_v2_for_test.md)
(Entry 248). **Test results, in-domain; reported whatever the outcome.**

- [verified] Run `2f296c2913e547238046ab3b46482c93`, commit `534935f`, Colab T4 runtime 2026.10
  (Python 3.13.16, torch 2.11.0+cu130), CPU scoring, two passes — `run_report.json`, export manifest.
- [verified] Registry: 4 lines, the v1 pair unchanged (byte prefix = the old `b0133fc8…` copy),
  hash chain intact, SHA-256 `7fde1fae…`; the first 3 lines hash to `claim.json` `registry_sha256`.
  Report: 83 of 83 integrity checks; `hypotheses` null — `metrics_report.json`.
- [verified] Same test input as v1: the v2 test log-Mel arrays (`ac6f1389…`) equal v1's —
  `run_report.json` `v1_log_mel_comparison`.
- [verified] Selection (seed 0, val-A, before the run): M = cnn-aug 0.0291, **crnn 0.0192**, aasist
  0.0446; crnn seeds M 0.0192 / 0.0200 / 0.0213 → bundle seed 1 (median) — `v2_search/search_report.json`,
  `selection_report.json`.
- [verified] Bundle seed (crnn-v2-seed1): EER 0.0015, 95% CI [0.0000, 0.0037]; ROC-AUC 1.0000
  (rounded; 0.99999 in the JSON) — `models`, `ci`.
- [verified] Forced binary at the risk-v2 threshold (p ≥ 0.5692): 6 FP / 1,320 REAL (FPR 0.0045,
  CI [0.0015, 0.0084]), 0 FN / 1,338 (recall 1.0 on FAKE_mp3 and FAKE_other).
- [verified] Three-way (band 0.1403 to 0.9980): bonafide 1,298 authentic / 0 synthetic / 22
  uncertain; spoof 0 / 1,085 / 253; deferral 10.35% overall, 1.67% of REAL, 18.9% of spoof (FAKE_mp3
  16.3%, FAKE_other 33.7%); no error on the 2,383 non-deferred clips.
- [verified] Seeds (score level): EER 0.0008 / 0.0015 / 0.0008, mean 0.0010 ± 0.0004 (sample SD) —
  `seeds`.

### 9.6 Limitations

- [doc] **In-domain only, as v1** (§6): an upper bound, not real-world behaviour. The v2 questions
  (does augmentation help on other recordings and on unseen noise?) are H8 (Stage 13) and H9 (Stage 14).
- [doc] **No v1–v2 comparison at this stage** (option A). Both runs sit at the ceiling (EERs of one or
  two clips); a difference here would be inside the CIs and is not reported as a finding.
- [verified] **All 6 forced-binary false positives fall in the band**: in three-way, no REAL clip is
  called synthetic (bonafide synthetic = 0). The deployed system shows these as "uncertain", not as
  "synthetic".
- [inference] **Asymmetric deferral, as v1, and uneven by subgroup:** FAKE_other is deferred about
  twice as often as FAKE_mp3 (33.7% vs 16.3%). Descriptive only: no hypothesis covers v2 subgroups at
  Stage 11, and nothing changes because of it (D57, D48 (5)); a point for the report's discussion.
- [verified] **Each test clip is its own D14 group** (2,658 groups), so the cluster bootstrap is a row
  bootstrap, as v1.

### 9.7 Questions the professor may ask

1. **Q:** D31 says the test split is used once. Why was it used a second time for v2?
   **A:** Once per frozen model set. D48 (7) pre-registered a separate v2 claim on 10 Nov, before the
   v1 claim. The registry keys claims by model set; the v2 claim required the registry to hold
   exactly the v1 pair (`registry.v1_pair_only`), and a second v2 claim is refused like a second v1
   one. Each model set was still tested once.
2. **Q:** Could the v1 test results have influenced how v2 was designed?
   **A:** No. D48 (6) required v2's design (candidates, selection metric, augmentation, policy method)
   to be approved and merged before the v1 claim. Selection then used val-A only and risk-v2 val-B
   only; a later change would have needed a logged decision, labelled exploratory.
3. **Q:** Why does the v2 report test no hypothesis?
   **A:** H1 and H5 are v1 hypotheses in Protocol §1. The v1–v2 comparisons are H8 (DEEP-VOICE, Stage
   13) and H9 (held-out noise, Stage 14). Adding a comparison on FoR test would be a new analysis
   after the plan. Option A was chosen on 17 Nov, before any v2 result.
4. **Q:** So is v2 better than v1?
   **A:** Not shown here, and not meant to be: on FoR test both are near perfect, so the data cannot
   separate them. v2 was built for robustness to other recordings and noise, which is what H8 and H9
   test.
5. **Q:** Why `crnn`, and why seed 1?
   **A:** D49: lowest M (mean val-A EER over the clean and four degraded copies in S) with seed 0:
   crnn 0.0192, cnn-aug 0.0291, aasist 0.0446. Then seeds 1 and 2 were trained; the bundle seed is
   the one with the median M (seed 1, 0.0200). No test data was involved.
6. **Q:** Forced binary has 6 false positives. Will the app call 6 genuine callers synthetic?
   **A:** No. All 6 are inside the uncertain band (bonafide synthetic = 0 in three-way), so the app
   shows them as uncertain. Forced binary is the D4 reporting view, not what the app shows.
7. **Q:** Why are 34% of FAKE_other clips deferred, against 16% of FAKE_mp3?
   **A:** It is a description, not a test. The band was fitted on clean val-B to defer about 10%
   overall; on test it defers 10.35%. Fakes without an MP3 step get less extreme scores more often,
   so more of them land in the band. None is called authentic, and no rule changes because of it.
8. **Q:** How do we know v2 saw exactly the same test input as v1?
   **A:** The runner compared the hash of the v2 test log-Mel arrays with v1's from v1's
   `run_report.json`: both `ac6f1389…`, `equal: true`.
9. **Q:** If v2's test results had been bad, would F5 still ship?
   **A:** Yes. D48 (5) fixed it in advance: once F5 is verified, v2 is deployed whatever its Stage 11
   or Stage 13 results; v1 stays the reference. The results are reported whatever they are.
10. **Q:** What does the v2 run hand on?
    **A:** The completed v2 record lets the F5 build pass its evidence check (D66 condition 2; F5
    `64d7464e…`, Entry 249). Stage 14 reads the stored clean v2 scores as its third model set (D48
    (8)), with no second clean pass. Stage 13 runs F5 once on DEEP-VOICE for H8.

### 9.8 How to verify it

Tests (synthetic, no data): `python -m pytest -q tests/evaluation/test_stage11_v2_run.py
tests/evaluation/test_stage11_v2_report.py`. Check the committed evidence (prints `True` on every line):

```python
import hashlib, json
from pathlib import Path
d = Path("docs/audit_evidence/stage11_v2_run"); h = lambda p: hashlib.sha256(Path(p).read_bytes()).hexdigest()
man = json.loads((d / "stage11_v2_export_manifest.json").read_bytes())
local = {"run/runner/" + n: d / n for n in ("claim.json", "environment.json", "environment_score.json",
         "features.json", "pip_freeze.txt", "scoring_started.json", "run_report.json")}
local |= {"run/metrics_report.json": d / "metrics_report.json", "run/metrics_report.md": Path("docs/results/stage11_v2_for_test.md"),
          "run/rehearsal/rehearsal_report.json": d / "rehearsal_report.json"}
for f in man["files"]:
    key = f["path"].split("stage11_v2/", 1)[1]
    if key in local: print(key, h(local[key]) == f["sha256"])
reg = Path("docs/audit_evidence/run_registry.jsonl")
lines = reg.read_bytes().splitlines(keepends=True)
print("registry", h(reg) == man["registry"]["sha256"] and len(lines) == 4,
      all(json.loads(lines[i])["prev_sha256"] == hashlib.sha256(lines[i - 1]).hexdigest() for i in (1, 2, 3)))
claim = json.loads((d / "claim.json").read_bytes())
print("claim", claim["registry_sha256"] == hashlib.sha256(b"".join(lines[:3])).hexdigest())
m = json.loads((d / "metrics_report.json").read_bytes())
print("checks", len(m["checks"]) == 83 and all(c["passed"] for c in m["checks"].values()))
print("no hypothesis", m["hypotheses"] is None)
```

The run cannot be repeated (D31). The report can be recomputed from the stored files with
`python -m src.evaluation.stage11_v2_report` (command in `docs/stage11_report.md` "v2 model set").
