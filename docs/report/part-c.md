# Part C — The v1 model pipeline (Stages 7–12)

**Author:** Donia Mabrouk (Part C owner, D26) · **Reviewers:** Khalil Dridi, Iheb Zemzemi (consumers
of Part C, D26) · **Status:** C.0–C.7 drafted · **Sources:** the Stage 7–12 briefs
in `docs/stages/` and the files they cite. Evidence paths are under `docs/audit_evidence/` unless
stated.

| § | Content | Source brief |
|---|---|---|
| C.0 | Introduction: data roles, metrics, rules fixed before results | Stage 4 brief §5; Execution Plan v3.0 §3–4 |
| C.1 | Stage 7 — Evaluation harness and MFCC/SVM baseline | [stage07-baseline.md](../stages/stage07-baseline.md) |
| C.2 | Stage 8 — CNN training | [stage08-cnn-training.md](../stages/stage08-cnn-training.md) |
| C.3 | Stage 9 — Model selection | [stage09-model-selection.md](../stages/stage09-model-selection.md) |
| C.4 | Stage 10 — Risk policy and calibration | [stage10-risk-policy.md](../stages/stage10-risk-policy.md) |
| C.5 | Stage 11 — The FoR test run (v1) | [stage11-for-test.md](../stages/stage11-for-test.md) §1–6 |
| C.6 | Stage 12 — ModelBundle v1 freeze (F4) and hand-over | [stage12-bundle-freeze.md](../stages/stage12-bundle-freeze.md) |
| C.7 | Discussion and limitations of Part C | §6 of each brief |

---

## C.0 Introduction

Part C turns the frozen dataset (F2) and the frozen preprocessing profile (F3) into a deployable,
frozen model: **ModelBundle v1 (F4)**, one unit made of the CNN checkpoint, the preprocessing profile
and the risk policy (Execution Plan v3.0 §4, rule 2). It has six stages. Stage 7 builds the shared
evaluation harness and an evaluation-only baseline; Stage 8 trains the CNN; Stage 9 selects its
configuration and seed; Stage 10 fits the risk policy; Stage 11 measures all v1 models once on the
FoR test split; Stage 12 freezes the bundle and hands it over to the API (Part E) and to the external
evaluation (Part D). Donia owned Part C; Khalil and Iheb, as the consumers of its outputs, reviewed it
(D26).

### C.0.1 Data and the role of each split

All of Part C uses the FoR-2sec recordings frozen in F2: 17,721 clips, 8,800 REAL and 8,921 FAKE
(7,592 FAKE_mp3, 1,329 FAKE_other) (`stage4_split/for2sec_split_report.md`). Stage 4 assigned them to
four splits while keeping near-duplicate groups together, because FoR has no speaker metadata (D14).
Each split has one job, so that no choice is judged on the data that made it:

| Split | Clips | Used for | Decision |
|---|---|---|---|
| train | 12,404 | fitting models (weights, scalers, normalization statistics) | — |
| val-A | 1,330 | model decisions: configuration, epoch, seed | D9 |
| val-B | 1,329 | the decision threshold and the calibration | D9 |
| test | 2,658 | one measurement per model set, at Stage 11 | D31, D41 |

Source: `stage4_split/for2sec_split_report.md`. Splitting validation into val-A and val-B was possible
because val-B still holds about 665 clips per class, above the 500 required by D9 (decision register,
D9). The test split was read once, through a reviewed runner that records the run in an append-only
registry and refuses a second run for the same model set (D31, D41). DEEP-VOICE, the external dataset,
is not used in Part C: the person who builds the models does not run the external test (Execution
Plan v3.0 §6).

### C.0.2 Metrics

Every model is measured with the same metrics (D4). The positive class is spoof. At score level:
equal error rate (EER) and ROC-AUC. At decision level, at the frozen threshold: accuracy, precision,
recall and F1, both forced-binary and on the clips the system did not defer; the three-way confusion
matrix (authentic / synthetic / uncertain); coverage and deferral rate; false-positive and
false-negative rates; class counts; and 95% confidence intervals. Accuracy is never reported alone.
One shared harness (Stage 7, §C.1) computes all of them, so numbers are comparable across stages.

### C.0.3 Rules fixed before results

Every choice that could be tuned to the data was written down before the data that judges it was
seen: the search spaces and tie rules (D30 for the CNN, D37 for the baseline), the threshold rule
(D29), the calibration and band rules (D44, D45) and the test-run procedure (D46). Every run records
its code commit, environment and input hashes, and its evidence is committed byte for byte. Results
below are labelled as validation, FoR test (in-domain) or hypothesis.

---

## C.1 Stage 7 — Evaluation harness and MFCC/SVM baseline

Stage 7 built two things the rest of the pipeline needed: one evaluation harness for every model and
split, and a simple reference model. Without the harness, numbers from different stages would not be
comparable; without the baseline, the first hypothesis (H1: the CNN does better than the baseline on
the FoR test) and the second research question (CNN vs baseline, in-domain and external) could not
be answered. The baseline is used for evaluation only and is never deployed (D7).

### C.1.1 Evaluation harness

The harness (`src/evaluation/`, PR #13) computes every D4 metric in one place: EER with a documented
threshold rule, ROC-AUC, decision metrics at a threshold, three-way decisions with coverage,
clustered bootstrap confidence intervals and the summary across seeds. It was tested on synthetic
data only, before any real result existed (`docs/evaluation_harness.md`).

### C.1.2 Baseline design

The baseline is an RBF support-vector machine on a 40-value MFCC vector: the mean and standard
deviation of 20 MFCC coefficients per clip, computed by the frozen F3 profile (D7, D39). It was chosen
because it is simple and well known, so that "the CNN is good" has a meaning.

Three rules were fixed before any validation result existed (D37):

- **Scaling.** Each of the 40 features is standardized with a mean and standard deviation fitted on
  the train split only, then applied unchanged everywhere else. The scaler is stored inside the
  baseline artifact, so the same scaling is always applied and is covered by the artifact hash
  (`docs/baseline.md`).
- **Grid and tie rule.** 16 configurations, C ∈ {0.1, 1, 10, 100} × γ ∈ {0.001, 0.01, 0.025, 0.1}, each
  trained on train and ranked by val-A EER; ties go to the smaller C, then the smaller γ. RBF-SVMs
  depend strongly on these two values, so the grid had to be fixed before the results, as D30 does
  for the CNN.
- **Score.** The continuous `decision_function` of the SVM, with no probability output. The same score
  is used for the threshold and in every stored score file.

The threshold follows D29: the val-B EER point of the selected model's score, forced binary, with no
calibration and no uncertain band. This is the same rule, on the same data, as the CNN's threshold
before its risk policy, so the comparison is fair. The FoR test split had no code path in Stage 7:
the MFCC cache refuses the test split before reading any file, and the run orchestrator has no split
argument (`docs/feature_cache.md`, `docs/baseline_run.md`; D31).

### C.1.3 The run

The run was made on Colab on 24 Oct 2026 from merge commit `297c352` on a clean checkout
(`notebooks/03_stage7_baseline.ipynb`). It computed the MFCC caches of train, val-A and val-B
(12,404 / 1,330 / 1,329 rows, equal to the split sizes), fitted the 16 configurations, selected one,
set the threshold and saved the artifact `baseline-v1`. Caches and fit were each run twice; both
outputs were byte-identical (`stage7_baseline/determinism.json`, Entry 74).

### C.1.4 Results (validation)

All 16 configurations, val-A EER (`stage7_baseline/selection_report.json`):

| C \ γ | 0.001 | 0.01 | 0.025 | 0.1 |
|---|---|---|---|---|
| 0.1 | 18.96% | 7.12% | 1.67% | 0.45% |
| 1 | 13.64% | 1.49% | 0.30% | 0.15% |
| 10 | 7.73% | 0.61% | 0.15% | **0.149%** |
| 100 | 2.12% | 0.45% | 0.15% | 0.149% |

- **Selected: C 10, γ 0.1**, val-A EER 0.149% (0.0014925). C 100, γ 0.1 gave exactly the same value;
  the pre-declared tie rule took the smaller C (`selection_report.json`).
- **Threshold** 0.13285804202427817 on the decision score; val-B EER **0.0** on 1,329 clips (660
  bonafide, 669 spoof) (`stage7_baseline/threshold_report.json`).
- **Artifact** `baseline-v1`, SHA-256 `42cc4d53…68df10a`; Python 3.13.16, scikit-learn 1.9.1
  (`stage7_baseline/run_report.json`).
- **Subgroups, descriptive only** (declared before the run, used for no decision): val-A EER 0.0 for
  REAL vs FAKE_mp3 and 0.30% for REAL vs FAKE_other; val-B 0.0 for both
  (`stage7_baseline/subgroup_report.json`).

These are validation results on FoR. The baseline's test result is reported with the CNN's in §C.5.

### C.1.5 Limitations

- **In-domain upper bound** (hypothesis). Train and validation share FoR's text-to-speech generators
  and probably speakers; grouping at 0.95 similarity removes near-duplicates only (D14). The numbers
  above therefore overstate performance on new data.
- **Possible shortcuts** (hypothesis). FAKE clips are band-limited (median 99%-energy bandwidth about
  3.3 kHz against about 5.1 kHz for REAL; on its own a weak separator, AUC 0.656, below the audit's
  0.75 flag, `docs/dataset_audit.md` §3.2) and differ slightly in loudness and silence (D39). MFCC summaries can capture all three; these are tested later as H6 and
  H7, outside Part C.
- **Threshold at the spoof edge.** With a val-B EER of exactly 0, the EER method returns the lowest
  spoof score on val-B, not the middle of the gap. On new data, missed spoofs are therefore more
  likely than false alarms (hypothesis).
- **Grid edge and flat optimum.** The selected γ 0.1 is the largest value in the grid, and five
  configurations lie between 0.149% and 0.152% (`selection_report.json`). Nothing outside the grid
  was tried.
- **Resolution.** With about 1,330 clips per validation set, one clip is about 0.15% of a class;
  error rates below about 0.1% cannot be separated.
- **H1 may not be decidable in-domain** (hypothesis). With the baseline near 0% EER, the FoR test may
  leave no room to show a CNN advantage. H1 was kept as pre-registered (§C.5).

---

## C.2 Stage 8 — CNN training

Stage 8 trained the model that the system deploys in v1: a small convolutional network (CNN) that
reads a 2-second clip as a log-Mel spectrogram and outputs one score, higher meaning more likely
synthetic. Every later stage (risk policy, test run, external run, API) uses the checkpoint it
produced. Its evidence is in `stage8_cnn/` and `docs/results/cnn_selection.md`.

### C.2.1 Design, fixed before any training

The design was approved as D42 before any CNN code existed, so nothing in it was shaped by
validation results:

- **Input.** The F3 log-Mel spectrogram, 64 Mel bins × 197 frames per clip (D39), computed once for
  train and val-A and cached, bound to the F2 hash and the F3 fingerprint. The cache refuses the
  test split in code (`docs/logmel_cache.md`).
- **Network.** 3 or 4 blocks of 3×3 convolution → batch normalization → ReLU → max-pooling, then
  global average pooling, dropout 0.3 and one output logit (`docs/cnn.md`).
- **Normalization.** Each Mel bin is standardized with a mean and standard deviation fitted on the
  train split only and stored in the checkpoint; there is no per-clip normalization (D42). As for the
  baseline scaler, the same values are then used everywhere.
- **Training.** Adam, binary cross-entropy, batch size 256 (set from the Stage 6 benchmark on a
  Tesla T4 and written in `configs/cnn.yaml` before training), at most 30 epochs (D30).
- **Early stopping on val-A.** After each epoch the run computes val-A EER and ROC-AUC. An epoch
  counts as an improvement only if its val-A EER is strictly lower than the best so far; the best
  epoch is restored at the end; training stops after 5 epochs without improvement or at 30 epochs
  (D42, `docs/cnn_training.md`). The strict rule makes each run's score well defined when the EER
  repeats.
- **Checkpoint.** Safetensors weights plus a strict-JSON description, no pickle, because a pickled
  checkpoint can execute code when it is loaded; the loader refuses a checkpoint whose bytes do not match the recorded
  hash (`docs/cnn.md`).
- **Tracking.** Every run is logged to Weights & Biases through an allow-list: run configuration,
  per-epoch train loss, val-A EER and ROC-AUC, epoch time and the final summary. Any key naming
  val-B, test or external data is refused, so no other split's numbers can reach the logs (D40).

### C.2.2 The run

The run used `notebooks/04_stage8_cnn.ipynb` on Colab. The notebook mounts Drive, checks out the exact reviewed
commit on a clean clone, checks the Python and torch versions, runs the full test suite, builds
the caches twice and compares them, trains, exports to Drive and re-verifies every hash after a
remount.

The first attempt, on 24 Oct, stopped at the test cell: a package named `tests` installed on the
Colab image shadowed the repository's own `tests/` folder. Nothing ran after that cell and no
result was seen. The fix went into the repository (PR #50, Entry 82), not into the notebook, so
that the official run would execute exactly the reviewed code.

The official run, on 26 Oct, started from commit `9be2f25` with Python 3.13.16, torch
2.11.0+cu130 and a Tesla T4 (`stage8_cnn/run_report.json`). The test cell passed 717 tests with no
failure, error or skip (`stage8_export_manifest.json`). The caches built twice were byte-identical
(12,404 train and 1,330 val-A rows). It trained six runs, the four search configurations and two
more seeds of the selected one (§C.3), each in about 5 s per epoch with a peak GPU memory of about
1.76 GiB (`run_report.json`, `search_report.json`). Three checkpoints and three reports were
exported; all nine exported files and the three checkpoint hashes were then recomputed locally from
the Drive download and matched (`stage8_cnn/README.md`, "Verification").

### C.2.3 Limitations

- **One run per configuration and seed.** GPU training is not promised to be bit-identical between
  runs (D42), and repeated runs were not measured.
- **Validation only.** Every number comes from val-A, the split used for early stopping and
  selection, so it is optimistic.
- **Checkpoints live on Drive, not in Git.** Their integrity rests on the recorded hashes
  (`run_report.json`, `checkpoint_sha256`); the bundle seed's checkpoint is frozen into F4 at Stage 12.

## C.3 Stage 9 — Model selection

Stage 9 decided which CNN goes forward. Both choices, the configuration and the seed, were made by
code inside the same run as Stage 8, by rules fixed before training, so no choice was made by hand
after seeing results.

### C.3.1 Rules

- **Grid** (D30): 3 or 4 convolution blocks × learning rate 1e-3 or 3e-4, each trained with seed 0.
  A run's score is its best val-A EER under the early-stopping rule of §C.2.1.
- **Selection**: the lowest score wins. Ties go to 3 blocks before 4, then to learning rate 1e-3
  before 3e-4 (D30).
- **Seeds** (D11): the winner is trained again with seeds 1 and 2; seed 0 reuses the search run.
  Three seeds make seed variation visible instead of hiding it in one lucky run.
- **Bundle seed** (D11, Protocol §5): the seed with the median val-A EER, the lowest seed if several
  share it. The deployed model is meant to be a typical seed, not the best one.

Only val-A is used, so val-B stays unseen until Stage 10 (D9).

### C.3.2 Results (validation)

Search, seed 0 (`stage8_cnn/search_report.json`); val-A has 660 bonafide and 670 spoof clips, so one
clip is 1/660 ≈ 0.152% or 1/670 ≈ 0.149%:

| Blocks | Learning rate | Best val-A EER | Best epoch | Epochs run |
|---|---|---|---|---|
| 3 | 1e-3 | 0.152% (1 clip) | 27 | 30 |
| 3 | 3e-4 | 0.597% (4 clips) | 26 | 30 |
| **4** | **1e-3** | **0.0** | 10 | 15 |
| 4 | 3e-4 | 0.152% (1 clip) | 17 | 22 |

- **Selected: 4 blocks, learning rate 1e-3**, a unique minimum; the tie rule was not needed
  (`tie_rule_decided` false, `stage8_cnn/selection_report.json`).
- **Seeds 0, 1, 2:** val-A EER 0.0 and ROC-AUC 1.000 at the best epoch for all three; best epochs
  10, 13 and 9, stopped at 15, 18 and 14 (`selection_report.json`).
- **Bundle seed 0.** All three seeds share the median EER of 0, so the tie rule chose the lowest
  seed (`selection_report.json`).
- The selection, the stopping epochs and the bundle seed were recomputed from the per-epoch
  histories, not from the summary fields, and matched the reports (`stage8_cnn/README.md`).

For reference, `baseline-v1` reached a val-A EER of 0.149% (§C.1.4), one clip away from the CNN's
0. This is not claimed as an improvement: the in-domain comparison of the two is H1, on the test
split (§C.5).

### C.3.3 Limitations

- **Resolution.** The selection rests on differences of 0 to 4 clips, and the three seeds cannot be
  told apart at all on val-A.
- **The bundle seed was chosen by tie-break.** With all three seeds at 0, seed 0 is not "the median
  performer" in any measurable sense.
- **Epoch cap** (hypothesis). Both 3-block runs reached their best epoch at 27 and 26 and stopped at
  the 30-epoch cap; a longer budget might have changed their score. D30 fixes the cap, so nothing
  was changed.
- **Too good to take at face value** (hypothesis). An EER of 0 for every seed is consistent with the
  in-domain cues described in §C.1.5 (bandwidth, loudness, silence). Bandwidth and silence are
  tested later as H6 and H7 and MP3 traces as H5; no pre-registered test targets loudness
  (`docs/results/cnn_selection.md` §8).

## C.4 Stage 10 — Risk policy and calibration

The CNN outputs a raw score. Stage 10 turned that score into the answer the system reports:
**authentic, synthetic or uncertain**, with a confidence and a risk level (LOW for authentic, MEDIUM
for uncertain, HIGH for synthetic; Protocol §6, `docs/risk_policy.md`). The policy, called `risk-v1`,
was fitted for the bundle-seed CNN (seed 0) on FoR val-B only, the split that chose neither the
model nor its epoch (D9). Every rule was fixed before any val-B score existed (Protocol §6, D12,
D44, D45), and one official run applied them by code. Evidence: `stage10_risk/` and
`docs/results/risk_policy_fit.md`.

### C.4.1 The three parts of the policy

1. **Calibration** (Platt scaling). Two parameters map the raw score `s` to a probability of spoof,
   `p = 1 / (1 + e^−(a·s + b))`. The fit uses smoothed targets (Platt 1999) instead of plain 0 and 1.
   The reason: if val-B is perfectly separable, plain logistic regression has no finite solution,
   every `p` becomes 0 or 1, and the uncertain band collapses; smoothed targets keep `p` strictly
   between 0 and 1. `a` must be positive, so calibration never changes the order of the scores:
   EER and ROC-AUC are the same on `s` and on `p` (`docs/risk_policy.md`, Why (b), (d)).
2. **Threshold.** The val-B EER point on `p` (D12).
3. **Uncertain band.** A band symmetric around the threshold, as wide as possible while deferring
   at most 10% of val-B (Protocol §6). Clips inside it are reported as uncertain, for the analyst
   to verify. The confidence shown is `max(p, 1 − p)`, rounded to two decimals.

The band rule lives in the core risk code (`src/risk`), not in research code, so the API and the
evaluation apply one and the same rule (PR #17).

### C.4.2 Decisions taken before the fit

- **D44, the calibration stop rule.** A pre-check on 1,260 synthetic fits shaped like val-B showed
  that the original stop rule (gradient norm below 1e-10) reported 334 converged fits as failures,
  because the computed gradient stalls at the resolution of 64-bit floats. D44 replaced it with a
  stop on the Newton decrement (λ²/2 ≤ 1e-12), plus guards against stalls and non-descent steps. It
  was decided before any val-B score existed; otherwise a false failure on real data would have
  forced a change after scoring (Entries 89–90).
- **D45, a policy for the bundle seed only.** The protocol fits one policy, for the deployed seed.
  Seeds 1 and 2 are reported at score level only; fitting policies for them would use val-B for no
  reported metric and create policies that could be confused with the frozen one (Entry 91).

### C.4.3 The run

The runner (`src/tuning/risk_run.py`, `docs/risk_run.md`) checks its inputs before scoring. It
reads the expected checkpoint hash and bundle seed from the committed Stage 8 evidence and refuses
any other checkpoint; it checks the F3 fingerprint, the F2 manifest hash and the val-A cache hash
against the values recorded in the checkpoint; it rescores val-A and requires the recorded EER. It
then scores val-B twice (identical), fits, refits (byte-identical) and writes four files, all or
nothing. Scoring runs on CPU, by design.

Before the official run, a manual pre-check on a Colab CPU runtime found that the val-A cache hash
was `9fbb1711…` instead of Stage 8's `4502eea2…`. No score had been computed; the runner's
provenance check would have stopped the run anyway. On a T4 GPU runtime the hash matched exactly, so
the notebook was restarted from its first cell at the same commit on the T4 runtime, still scoring
on CPU (`docs/results/risk_policy_fit.md` §5; the session details are Donia's account, as the
notebook outputs are not committed). Whether the processor or a change in the Colab image caused
the difference cannot be separated by this run (hypothesis). The finding shaped Stage 11: its
runtime had to be fixed before any test access (D46 (1), §C.5).

The official run (`notebooks/05`, 28 Oct, commit `11c07fe`) passed 760 tests and every check
(`stage10_risk/stage10_export_manifest.json`, `run_report.json`). The checkpoint was Stage 8's seed 0
(`c33eb820…958932`), and its val-A EER, recomputed, was 0.0 as recorded (`run_report.json`).

### C.4.4 Results (validation, on the fit split)

From `stage10_risk/risk_policy.json` and `diagnostics_report.json`:

| | Value |
|---|---|
| Platt `a`, `b` | 1.04032, 5.62518 |
| Threshold on `p` | 0.63331 |
| Band half-width on `p` | 0.36364, so the band runs from `p` 0.2697 to 0.9969 |
| Deferral on val-B | 132 of 1,329 clips (9.93%), target ≤ 10% |
| EER, ROC-AUC (raw and `p`, identical) | 0.149%, 0.99998 |
| Forced binary errors | 0 false positives, 1 false negative |

Three-way decisions on val-B (`diagnostics_report.json`):

| True class | Authentic | Uncertain | Synthetic |
|---|---|---|---|
| Bonafide (660) | 657 | 3 | 0 |
| Spoof (669) | 1 | 129 | 539 |

- **Not separable.** The lowest spoof score (raw −7.17) lies below the highest bonafide score (raw
  −4.89). The one spoof clip classified authentic is FAKE_other; subgroup EER is 0.0 for REAL vs
  FAKE_mp3 and 1.0% for REAL vs FAKE_other (`diagnostics_report.json`; results §3).
- **The band falls on the spoof side.** 129 of the 132 deferred clips are spoof: 19.3% of spoof clips
  are deferred against 0.45% of bonafide clips (results §3).
- **Confidence can show 1.00 for an uncertain clip.** The band reaches `p` 0.997, and the confidence
  `max(p, 1 − p)` rounds to 1.00. The interface must therefore show the prediction next to the
  confidence (`docs/risk_policy.md`, Why (d); later D63 / ADR 0016 for the API fields).
- The policy file was frozen into F4 by its SHA-256 `a74f1f51…f4966c1` (§C.6).

### C.4.5 Limitations

- **Validation on the fit split.** Every value comes from val-B, the data the policy was fitted on.
  There are no confidence intervals (D4 asks for them on the test split), and one clip is about
  0.15% of either class.
- **Asymmetric deferral.** The band is symmetric on `p`, but on val-B almost all clips inside it are
  spoof (129 of 132): the uncertain answer costs spoof clips coverage, while bonafide clips are
  almost always answered directly. Whether this holds on other data is not known from val-B.
- **In-domain upper bound** (inference). The CNN and the baseline differ on val-B by one clip, which
  ranks nothing; the numbers say nothing about external data (results §4).
- **Unpinned feature libraries.** scipy, soxr, numba and llvmlite were not pinned, and Stage 8 did
  not record their versions. The CPU-vs-T4 finding shows why exact bytes depend on the runtime.

## C.5 Stage 11 — The FoR test run (v1)

Stage 11 measured the finished v1 models on the FoR **test** split, which no earlier stage had read,
and it did so exactly once (D31). Four models were scored on the same 2,658 clips: the baseline
`baseline-v1` and the three CNN seeds (`cnn-v1-seed0` to `seed2`). The bundle-seed CNN (seed 0) was
also passed through the frozen policy `risk-v1` (§C.4). Every reporting rule was fixed before the run
(D57). The results below are **FoR test results: in-domain**, from the same corpus as the training
data. Generalization to other data is H2, tested on DEEP-VOICE at Stage 13 by another owner (rule 4 of
`docs/report/README.md`), and is not reported here. Evidence: `stage11_run/` and
`docs/results/stage11_for_test.md`.

### C.5.1 How the run was guarded

A test result that can be seen twice can be chosen. Stage 11 was therefore built so that a second
run is refused in code, not only by agreement:

1. **Registry and per-clip storage first** (D41). An append-only, hash-chained registry is keyed by
   dataset, split, purpose and model set; a second `stage11_test` claim for the same model set is
   refused (`docs/clip_scores.md`; `docs/evaluation_harness.md`, "Run registry"). Every model's
   per-clip scores are stored (clip ID, label, D14 group, raw score; for seed 0 also `p` and the
   prediction), so that every later number about these models comes from these files, never from a
   second test pass (D41, D45).
2. **The procedure** (D46). A pinned T4 runtime, scoring on CPU, an asserted environment, a
   reproduction gate on the validation caches, test features kept in memory only, a claim written
   durably to Drive **before** the first test audio was read, and a rerun rule fixed in advance.
   Reading test audio counts as test access, so the claim comes first.
3. **The runner** (`docs/stage11_run.md`) has three steps: `rehearse` (a dry run on validation with
   known answers), `claim` (every check, then the registry claim, no audio) and `score` (a once-only
   marker, the checks again, features and scores computed twice and compared byte for byte, the
   per-clip files, then `completed`).
4. **The report** (`docs/stage11_report.md`) is computed from the stored files only: first integrity
   checks, then the D4 metrics, the confidence intervals, H1, H5 and the seed rows, under the
   conventions of D57. D57 fixed, before any result, how H1 and H5 are computed and which metrics get
   confidence intervals, so that no result could choose them.
5. **Ordering gate** (D48 (6)). The design of model v2, including D56, was approved before the claim,
   so no test result could shape v2.

The baseline was evaluated with its own threshold, the val-B EER point fixed at Stage 7, in forced
binary only (D29). This keeps the comparison fair without giving an evaluation-only model a risk
policy.

### C.5.2 The dry run found a real problem: D58

The first dry run stopped at the reproduction gate before any claim (Entry 159). The baseline's val-A
MFCC cache built on the T4 runtime (`72a28d7e…`) was not byte-equal to Stage 7's (`04227c58…`), while
the log-Mel cache on the same T4 matched Stage 8 exactly. A diagnostic on validation data only
showed that each cache reproduced byte for byte only on the processor type it was first built on:
Stage 7 on a CPU runtime without AVX-512, Stages 8 and 10 on the T4 with AVX-512 (Entry 159,
inference, strongly supported). This is the same effect as the CPU-vs-T4 finding at Stage 10 (§C.4.3).
No single Colab machine could meet D46 (4) as written.

The rerun rule (D46 (8)) required a logged decision before Stage 11 could continue. **D58** kept the
exact log-Mel gate for the CNN, the primary model, and replaced the baseline's exact MFCC gate by a
check against a reference built on a CPU runtime (byte-equal to Stage 7) within a fixed tolerance,
plus identical baseline decisions on validation. The runtime was pinned to Colab version 2026.10. On
the run's T4, the gate passed (`stage11_run/rehearsal/rehearsal_report.json`):

| D58 check (validation only) | Result |
|---|---|
| MFCC vs the CPU reference, val-A and val-B | within tolerance (atol 1e-6, rtol 1e-5); max absolute difference 7.6e-6 |
| Baseline score difference, T4 vs reference MFCC | at most 4.7e-7 (val-A) and 4.4e-7 (val-B) |
| Baseline decisions | identical on both splits; one val-B clip within that distance of the threshold, same decision |

The second dry run passed, and no claim had been made and no test audio read before it (Entries 159,
161).

### C.5.3 The run

The official run took place on 10 Nov 2026 from commit `8219562` (run `d5306a55…`), on a Colab T4
runtime, version 2026.10 (Python 3.13.16, torch 2.11.0+cu130, Intel Xeon @ 2.00 GHz with AVX-512),
scoring on CPU in batches of 256, in two passes (`stage11_run/run_report.json`, `environment.json`).
The order was: rehearsal passed, claim, Drive flush and remount, the claim verified on Drive, scoring
(marker 16:18:39 UTC, `completed` 16:21:50 UTC), the report, and the export verified after a remount
(Entry 161). The registry holds two lines for this run, `started` and `completed`, with an intact
hash chain (SHA-256 `b0133fc8…`, `stage11_run/README.md`, "Binding"); the report passed 84 of 84
integrity checks (`metrics_report.json`).

Two incidents happened after the run's own writes and are recorded in Entry 161: the laptop slept
and a key press interrupted the notebook's output-reading loop after `completed` had been recorded,
and an inspection cell rebound a name that the export cell needed. Neither involved scoring or test
access; both were checked read-only and recovered without a second `score`. The lesson went into
`docs/stage11_run.md`: sleep disabled, no key presses in the Colab tab during a long cell.

The report was later reproduced from the stored files only. On the run's platform it was byte
identical; on Windows with Python 3.14, 69 of 2,658 recomputed `p` values differed from the stored
ones by at most one unit in the last place, with no decision change (Entry 161).

### C.5.4 Results (FoR test, in-domain)

The test split held 2,658 clips: 1,320 REAL and 1,338 FAKE (1,139 FAKE_mp3, 199 FAKE_other)
(`run_report.json`). All values below are from `stage11_run/metrics_report.json`. Confidence intervals
are 95% percentile cluster-bootstrap intervals (2,000 resamples, clusters = D14 groups; D57).

**Score level** (raw score):

| Model | EER | 95% CI | ROC-AUC |
|---|---|---|---|
| `baseline-v1` | 0.0015 (0.149%) | [0, 0.0030] | 0.999996 |
| `cnn-v1-seed0` (bundle seed) | 0.00076 (0.076%) | [0, 0.0024] | 0.99996 |
| `cnn-v1-seed1` | 0.0015 | — | 0.99999 |
| `cnn-v1-seed2` | 0.0015 | — | 0.99996 |

The three seeds' EER has a mean of 0.0013 and a sample standard deviation of 0.0004; it is a rough
spread over three values, reported next to the bundle-seed intervals, not instead of them
(`metrics_report.json`, "seeds"; Protocol §5).

**Decision level, forced binary** (each model at its frozen threshold: the baseline's D29 threshold,
the CNN's `risk-v1` threshold on `p`):

| Model | False positives (of 1,320 REAL) | False negatives (of 1,338 FAKE) | FPR, 95% CI | FNR, 95% CI |
|---|---|---|---|---|
| `baseline-v1` | 0 | 5 (4 FAKE_mp3, 1 FAKE_other) | 0 (collapsed) | 0.0037 [0.0007, 0.0074] |
| `cnn-v1-seed0` | 3 | 0 | 0.0023 [0, 0.0053] | 0 (collapsed) |

**Three-way decisions** (bundle CNN with `risk-v1`):

| True class | Authentic | Synthetic | Uncertain |
|---|---|---|---|
| REAL (1,320) | 1,314 | 0 | 6 |
| FAKE (1,338) | 0 | 1,071 | 267 |

The system deferred 273 clips, 10.3% of the split: 0.45% of REAL clips and 20.0% of FAKE clips.
On the 2,385 clips it answered, it made no error (1,314 true negatives, 1,071 true positives).
By subgroup, 19.8% of FAKE_mp3 and 21.1% of FAKE_other clips were deferred.

**The two pre-registered comparisons:**

- **H1, the CNN against the baseline: not supported.** The rule: the difference d = EER(baseline) −
  EER(bundle CNN) must be above 0 and the lower bound of its paired 95% interval above 0 (Protocol §1,
  D57 (6)). d was 0.00074, with an interval of [−0.0022, 0.0022]: the CNN's EER was lower by about one
  clip, and the interval includes zero.
- **H5, reliance on MP3 artefacts: not supported.** The rule: the CNN's forced-binary recall on
  FAKE_mp3 minus its recall on FAKE_other must be at least 0.05, with the interval's lower bound
  above 0 (Protocol §7, D57 (5)). Both recalls were 1.0 (1,139 of 1,139 and 199 of 199), so d was
  exactly 0 and the interval collapsed at 0.

### C.5.5 Limitations

- **In-domain only.** The test clips come from the same corpus, TTS systems and pipeline as the
  training clips. Near-perfect values here are an upper bound, not an estimate of behaviour on other
  data (Stage 11 brief §6).
- **Ceiling effects make H1 and H5 weak tests** (inference). With EERs of one or two clips and recall
  at 1.0, the intervals are wide (H1) or collapse (H5). "Not supported" means "not shown": it does not
  mean the CNN is no better than the baseline, nor that it has no MP3 shortcut. FAKE_other has only 199
  clips (Stage 11 brief §6; threat model T5).
- **Other shortcuts are tested later**, from these stored files: bandwidth (H6, Stage 14), pauses (H7)
  and loudness (D43, both Stage 16). Their results belong to those stages.
- **Asymmetric deferral.** As on val-B (§C.4.4), the band deferred one fake in five but fewer than one
  genuine clip in two hundred. A deferred fake is reported as uncertain (MEDIUM risk) instead of
  synthetic (HIGH). Nothing was changed because of this result (D57); the interface must make
  "uncertain" clear to the analyst.
- **Baseline features on the T4** (D58 (5)). They differ from a CPU computation at float precision;
  decisions on validation were identical, but test clips near the threshold cannot be checked without
  a second test pass.
- **No real clustering.** Each test clip is its own D14 group (2,658 groups), so the cluster
  bootstrap is in effect a row bootstrap. The report is byte-reproducible only on the run's platform
  (Entry 161).

## C.6 Stage 12 — ModelBundle v1 freeze (F4) and hand-over

Stage 12 packed the finished v1 system into one frozen, verifiable unit, the **ModelBundle**: the CNN
checkpoint (Stage 8, bundle seed 0), the preprocessing profile (F3, Stage 6) and the risk policy
`risk-v1` (Stage 10), with a manifest recording the SHA-256 of every file (Protocol §6, §12). The
bundle is what the API loads and what the external evaluation scores with, so both use exactly the
model, profile and thresholds that FoR validated. Nothing was re-trained or re-fitted and no audio
was read: every file was copied byte for byte from its source. Evidence: `stage12_bundle/` and
`docs/model_bundle.md`.

### C.6.1 Why one frozen unit

Model, profile and policy are frozen together before the external run (D2). A threshold or a profile
changed after seeing external results would make that test meaningless: the numbers would describe a
system tuned on the data that is supposed to judge it. Freezing the three parts as one unit, checked
by hash, makes such a change visible: any change is a new bundle, with a new version and a new
decision.

The baseline is not in the bundle (D36, D7). It exists to be evaluated, never deployed. Its artifact
hash (`42cc4d53…`) is recorded next to F4, so that the external evaluation scores the same baseline
that Stage 11 measured (`stage12_bundle/f4_record.json`, "baseline").

### C.6.2 Format, loader and tool

1. **Format and verifying loader** (PR #19, `docs/model_bundle.md`). One folder holds the manifest,
   the policy, the profile and the checkpoint. The manifest is strict, file names are plain (no path
   tricks), and the bytes that are hashed are the bytes that are parsed. The loader refuses to start
   if any hash, file or version does not match.
2. **D59, the checkpoint layout.** The Stage 8 checkpoint is two files, `checkpoint.json` and
   `weights.safetensors`, identified by a combined hash (D42). The bundle keeps them as a
   `checkpoint/` folder and records both file hashes and the combined hash, which must equal Stage 8's
   `c33eb820…`. The model's identity therefore stays the Stage 8 bytes, and the reviewed loader, which
   never unpickles (D42), is reused unchanged.
3. **The F4 tool** (PR #124, `python -m src.bundle.f4 build|verify`). It types no expected value: it
   reads each one from the committed evidence and cross-checks the sources, for example the
   checkpoint hash from Stage 8 against the one in the Stage 10 run report.

### C.6.3 Build, freeze and hand-over

The bundle was built on 12 Nov 2026 from a clean `main` at `ea5544a`: the tool copied the files,
hashed them again, wrote the manifest last and loaded everything back through `load_bundle_model`.
All 29 checks passed (`f4_record.json`, "checks"): the cross-checked sources, both checkpoint files by
size and hash, every manifest value, and the model loaded. The Drive copy was uploaded, downloaded
again and verified (Entry 168). The bundle tests passed: 122 passed, 1 skipped, the Windows symlink
case (Entry 167).

**D60 made the freeze: F4 is the manifest hash** `edf4a205…40efc`. A file cannot contain its own
hash, so the decision register is the outside anchor that detects an edited manifest. The manifest
and the record were committed; the checkpoint was not, because model files stay out of Git (AGENTS.md
rule 7). The manifest reproduces byte for byte from the committed evidence, commit and date, checked
independently on Linux (`stage12_bundle/README.md`, "How it was checked").

| F4 component | Version | SHA-256 |
|---|---|---|
| Manifest (= F4, D60) | `bundle-v1`, schema 2 | `edf4a205…40efc` (1,027 bytes) |
| Checkpoint (combined) | `cnn-v1`, seed 0 | `c33eb820…958932` |
| — `checkpoint.json` | | `dc0f8b0e…` |
| — `weights.safetensors` | | `6722f858…` |
| Profile | `preprocessing-v1` | `7bd35bfd…` |
| Policy | `risk-v1` | `a74f1f51…` |
| F2 ledger | | `c9fc2e23…` |

Source: `stage12_bundle/bundle_manifest.json` (created 2026-11-12T22:40:45Z, commit `ea5544a`); the
manifest hash recomputed from the committed file.

**Hand-over.** On 15 Nov 2026, Iheb (the API, the C→E hand-over) and Khalil (the external run, C→D)
each ran `verify` on their own Drive copy and got the D60 manifest hash and `F4 verify OK`
(Entry 174). Stage 12's teach-back (D32) was held with both, and Malak, the same day.

**What happened to F4 next.** Iheb replaced the API's mock analyzer with F4 in the process pool
(P1, Entry 217; D48 (5)). The API later moved to the v2 bundle F5 (PR #207, Entry 261), which is
reported in Track V. F4 remains the v1 model set for the external evaluation (D48 (5)).

### C.6.4 Limitations

- **The bundle proves identity, not quality.** It guarantees that the API and the external run use
  the validated v1 system. How good that system is on new data is the external run's question (H2),
  not this stage's.
- **Two ways to misuse the loader.** Callers must use the profile parsed from the verified bytes
  (`LoadedBundle.profile`), never re-read the profile path; and `load_bundle` hashes the weights but
  does not parse them, so scoring must go through `load_bundle_model`, which does both
  (`docs/model_bundle.md`, Limitations).
- **The checkpoint is not in Git.** F4's bytes live on Drive; the committed manifest and record are
  what any copy is checked against.
- **The API integration is not this stage's evidence.** It was Iheb's work (P1) and is reported in
  his part.

## C.7 Discussion and limitations of Part C

Part C delivered what it set out to deliver: a frozen, verifiable v1 model, **F4**, built under rules
that were written down before the data that judged them was seen, and measured once on the FoR test
split. This section draws together what the six stages show when read as one pipeline, and what they
cannot show. It uses only the results of §C.1–C.6; the external evaluation, the robustness tests and
the shortcut tests belong to other parts (rule 4 of `docs/report/README.md`).

### C.7.1 The guards worked, including against our own mistakes

Two findings that could have corrupted a result were caught before they could, by checks built in
for that purpose:

- At Stage 10, a manual pre-check found that the val-A cache built on a Colab CPU runtime did not
  match Stage 8's. No score had been computed, and the runner's provenance check would have stopped
  the run in any case (§C.4.3).
- At Stage 11, the first dry run stopped at the reproduction gate on the baseline's MFCC, before any
  claim and before any test audio was read. The rerun rule (D46 (8)) then required a logged decision,
  D58, instead of a quiet fix (§C.5.2).

The test split was read once, with the claim recorded before the first read and a second claim
refused in code (§C.5.1). The incidents of the official run happened after its own writes and were
recorded as they happened (Entry 161). The point is not that nothing went wrong; it is that what went
wrong was visible, recorded and decided in the open.

### C.7.2 Every in-domain result sits at the ceiling

Every stage measured near-perfect separation on FoR: a val-A EER of about 0.15% for the baseline
(§C.1.4), 0 for all three CNN seeds (§C.3.2), one forced-binary error on val-B (§C.4.4), and test EERs
of 0.0015 for the baseline and 0.00076 for the bundle CNN (§C.5.4). Three consequences follow.

- **The data cannot rank the models.** One clip is about 0.15% of a validation class. The
  configuration choice rests on differences of 0 to 4 clips, the seeds cannot be told apart, and the
  bundle seed was chosen by the tie-break rule (§C.3.3). On the test split, the three seeds again
  differ by one or two clips (EER mean 0.0013, sample SD 0.0004; §C.5.4).
- **The two pre-registered comparisons could not succeed.** H1 (the CNN beats the baseline) and H5
  (reliance on MP3 artefacts) were both "not supported" (§C.5.4). This was foreseen at Stage 7, which
  noted that H1 might not be decidable in-domain (§C.1.5); the hypotheses were still reported as
  pre-registered and not reworded afterwards. "Not supported" here means "not shown": it is not
  evidence that the two models are equal, or that there is no MP3 shortcut.
- **These numbers are an upper bound.** Train, validation and test share FoR's text-to-speech
  generators, its pipeline and probably its speakers, and the grouping removed near-duplicates only
  (D14). The numbers say how well the models separate FoR, not how they behave on other recordings
  (hypothesis, stated from Stage 7 on).

### C.7.3 The shortcut question is open

The near-perfect scores are consistent with the models using recording conditions rather than
signs of synthesis (hypothesis). FAKE clips in FoR are band-limited and differ slightly in loudness and
silence (§C.1.5; D39), and most of them passed through MP3 (1,139 of 1,338 test fakes, §C.5.4). Part
C could not test this: H5, the one shortcut test inside Part C, sat at the ceiling with recall 1.0 in
both subgroups. Bandwidth (H6) and silence (H7) are tested from the stored Stage 11 scores in later
stages, and no pre-registered test targets loudness (§C.3.3). Whether the v1 model generalizes is the
external evaluation's question (H2). Part C states the risk; it does not settle it.

### C.7.4 The uncertain band costs fakes, not genuine voices

The band behaved the same way on the fit split and on the test split. On val-B it deferred 19.3% of
spoof clips and 0.45% of bonafide clips (§C.4.4); on the test split, 20.0% of FAKE and 0.45% of REAL
clips (§C.5.4). On the test clips it did answer, it made no error. For the user, this means one fake
in five is reported as **uncertain** (MEDIUM risk) instead of **synthetic** (HIGH), while a genuine
voice is almost never held back. The band does what it was designed to do, which is to hand doubtful
cases to an analyst, but its cost falls on one side. Two interface rules follow from it and from the
confidence rounding (§C.4.4): "uncertain" must be clear to the analyst, and the prediction is shown
next to the confidence. Nothing in the policy was changed because of the test result (D57).

### C.7.5 Exact reproduction is bound to the processor

The same code produced different feature bytes on a Colab CPU runtime and on a T4 runtime (§C.4.3).
At Stage 10 this could not be separated from a change in the Colab image; at Stage 11, with both
runtimes on the same pinned version 2026.10, the difference remained (§C.5.2; Entry 159). Recomputing the bundle CNN's `p` on Windows differed in the last
digit for 69 test clips, with no decision change (§C.5.3). Each cache reproduced exactly only on the
processor type it was first built on (Entry 159, inference, strongly supported). The response was
graded, not uniform: the CNN, the deployed model, kept a byte-exact gate on its log-Mel features; the
evaluation-only baseline got a documented tolerance plus identical decisions on validation (D58); the
runtime version was pinned and every run records its environment. Some feature libraries (scipy,
soxr, numba, llvmlite) were not pinned and their versions were not recorded at Stage 8 (§C.4.5). The
practical lesson: a byte-exact claim must name the platform it was made on.

### C.7.6 What Part C does not claim

- **No external result.** Part C makes no claim about DEEP-VOICE or about real-world audio.
- **No robustness result.** The v1 models were not tested here under noise, compression or other
  degradations.
- **No quality guarantee from the bundle.** F4 proves which model is deployed, not how good it is
  (§C.6.4).
- **Single training runs.** Each configuration and seed was trained once; repeated GPU runs were not
  measured (§C.2.3).

The v2 model set, whose design was approved before the Stage 11 claim (D48 (6)), is reported in
Track V.
