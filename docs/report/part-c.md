# Part C — The v1 model pipeline (Stages 7–12)

**Author:** Donia Mabrouk (Part C owner, D26) · **Reviewers:** Khalil Dridi, Iheb Zemzemi (consumers
of Part C, D26) · **Status:** C.0–C.4 drafted; C.5–C.7 to write · **Sources:** the Stage 7–12 briefs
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

*To write from the Stage 11 brief §1–6.*

## C.6 Stage 12 — ModelBundle v1 freeze (F4) and hand-over

*To write from the Stage 12 brief.*

## C.7 Discussion and limitations of Part C

*To write from §6 of each brief.*
