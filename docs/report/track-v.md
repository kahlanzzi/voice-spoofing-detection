# Track V — Model v2 (V1–V5, F5)

**Author:** Donia Mabrouk (Track V lead, Execution Plan v3.0 §6); step V1 by Malak Ben Salem
(Execution Plan v3.0 §9 V1) · **Reviewers:** Khalil Dridi (required, D26), Iheb Zemzemi (F5 consumer,
API), Malak Ben Salem (V1) · **Status:** drafted · **Sources:** the Track V brief
[`docs/stages/trackV-model-v2.md`](../stages/trackV-model-v2.md) §1–6 and, for the v2 FoR test run,
[`docs/stages/stage11-for-test.md`](../stages/stage11-for-test.md) §9. Evidence paths are under
`docs/audit_evidence/` unless stated.

| § | Content | Source |
|---|---|---|
| V.0 | Introduction: why a second model, what changed, the rules fixed first | Track V brief §1, §3 step 1, §4 |
| V.1 | Step V1 — augmentation and the selection set S (Malak) | Track V brief §3 steps 2, 4 |
| V.2 | Step V2 — the three candidates and the training tools | Track V brief §3 step 3 |
| V.3 | Step V3 — training and selection | Track V brief §3 steps 5–7, §5 |
| V.4 | Step V4 — `risk-v2` and the v2 FoR test run | Track V brief §3 steps 8–9; Stage 11 brief §9 |
| V.5 | Step V5 — ModelBundle v2 freeze (F5) and hand-over | Track V brief §3 step 10 |
| V.6 | Discussion and limitations of Track V | Track V brief §6; Stage 11 brief §9.6 |

---

## V.0 Introduction

Part C ended with a v1 model that separated FoR almost perfectly (§C.7.2). Model v2 answers two
points the professor raised at the midterm (Execution Plan v3.0 §2): to go beyond the plain CNN, and
to train on audio closer to real calls than FoR's clean clips. Track V built that model in five steps,
V1 to V5, and froze it as **F5**, the model the system deploys (D48 (5)).

Three things changed from v1, and everything else was kept, so that the differences can be traced:

- **Training data.** Each training clip was degraded on the fly with one of five families (recorded
  noise, reverberation, codecs, gain, RawBoost), applied to REAL and FAKE clips alike (D50, D56).
- **Architecture.** Three candidates were compared: the v1 network trained on the new data
  (`cnn-aug`), a CNN with a recurrent layer (`crnn`), and a published spoofing model (`aasist`) (D49,
  D61).
- **Selection metric.** v1 already reached a val-A EER of 0, so clean val-A could not rank models. v2
  was selected on **M**, the mean val-A EER over five fixed versions of val-A, the selection set S
  (D49).

The data splits, the preprocessing profile F3, the v1 risk-policy method and the test procedure were
not changed. DEEP-VOICE was not used. The FoR test split was read once, in the v2 model set's own run
(§V.4); val-B was read only to fit `risk-v2`.

**Rules before results.** D48–D50 were approved on 10 Nov 2026 (PR #111) and D56 the same day
(PR #116), both before the v1 test claim, so no FoR test result could shape v2 (D48 (6)). D61 was
approved on 13 Nov (PR #127), before any v2 training. The deployed model was also fixed in advance:
once F5 is verified, v2 ships whatever its test or external results (D48 (5)). Otherwise the external
data would choose the model it is meant to judge.

All results below are **validation** results, except §V.4.3, which is the **FoR test, in-domain**.
Whether v2 generalizes better than v1 is tested in other parts (H8 at Stage 13, H9 at Stage 14), and
their results are not reported here (rule 4 of `docs/report/README.md`). H8 was not established: the
Stage 13 external run was declared invalid, with no accepted external result and no rerun (D74).

---

## V.1 Step V1 — Augmentation and the selection set S

Step V1 was Malak's (Execution Plan v3.0 §9); Donia reviewed it.

### V.1.1 The augmentation (D50, D56)

The augmentation module (`docs/augmentation.md`, PR #126, Entry 169) applies to the train split only.
With probability 0.8 a clip is degraded, and the family is drawn uniformly from five; the same draw
rule applies to REAL and FAKE clips, so the model cannot learn "degraded means fake". Two choices
protect the later robustness test (H9): **no white noise**, and none of the Stage 14 grid's exact
conditions (no MP3 at 32, 64 or 128 kbit/s, no plain low-pass filter), so Stage 14 keeps one family
the model never saw (D50). For the same reason RawBoost uses algorithm 1, not algorithm 3, which starts
from white noise (D56). Codecs are sampled 1/7 each (D56).

The mix was checked on the first training epoch: 2,522 of 12,404 clips clean (20.3%) and 1,925 to
2,018 per family (about 16% each), as D50 asks (0.2 clean, 0.16 per family)
(`v2_search/search_report.json`, epoch-1 history, identical for the three candidates).

### V.1.2 Corpora and tools, pinned

The noise and room sources are public corpora, each split 50/50 by file between training and the
selection set, so S never contains a noise or room recording that training used
(`trackV_v1b/corpus_and_tool_pins.json`, PR #131, Entry 180):

| Source | Files | Training half | Selection half |
|---|---|---|---|
| MUSAN noise (OpenSLR 17) | 930 | 465 | 465 |
| RIRS_NOISES rooms (OpenSLR 28) | 60,325 | 30,162 | 30,163 |

Archives and licences are pinned by SHA-256, and the codec tool is pinned to FFmpeg `6.1.1-3ubuntu5`
with the three encoders it needs.

### V.1.3 The selection set S, and D64

S holds the 1,330 val-A clips in five conditions, 6,650 clips in all: clean, recorded noise at 10 dB,
reverberation, Opus at 16 kbit/s and narrowband μ-law (`v2_search/search_report.json` keys;
Track V brief §2). It is built from a fixed recipe, so every candidate is judged on the same audio.

**D64.** The recipe had been generated with Colab's SciPy 1.16.3 instead of the pinned 1.18.1. It was
regenerated on the training runtime: only the 1,330 reverberation hashes changed, the sources, seeds
and parameters were identical, and S had not yet been used by any training or selection (PR #140,
Entry 205). The rule behind it: evidence must match the runtime that trains. On the training runtime,
all 6,650 waveforms were then rebuilt and matched to the D64 recipe (notebook 08, 22 Nov, Entries 215
and 240).

---

## V.2 Step V2 — The three candidates

The candidates were fixed before any training, with one pre-declared configuration and one seed each
(D49). Every candidate sees 2 seconds of 16 kHz audio, outputs one logit, is trained with binary
cross-entropy for at most 30 epochs, and uses no stochastic weight averaging (D61), so that the
comparison does not mix losses or budgets (`docs/v2_candidates.md`, PR #127, Entry 170). `cnn-aug` and
`crnn` take the F3 log-Mel (64 × 197), standardized with statistics from the clean, un-augmented
training clips (D61 (5)); `aasist` takes the waveform itself (32,000 samples), as published.

| Candidate | What it is | Why it is in the set | Trainable parameters |
|---|---|---|---|
| `cnn-aug` | The v1 network (D42), unchanged, trained with augmentation | A control: against `crnn`, it separates the effect of the architecture from the effect of the data | 97,761 |
| `crnn` | A CNN front-end followed by a bidirectional LSTM | Adds a model of how the signal changes over time | 319,585 |
| `aasist` | A published spoofing-specific model, ported from `clovaai/aasist` (`a04c986`) with credit and licence | A strong reference from the literature | 297,705 |

Source for the parameter counts: `v2_search/search_report.json`. D61 adapted `aasist` to the common
rules: one logit with BCE, 2-second input, 30 epochs, no tuning. The port was checked against the
reference implementation's output (maximum difference 0, Entry 240).

The training tools were written before training: the training code (PR #129, Entry 172); batch sizes
256 / 256 / 32 from a T4 benchmark recorded beforehand (PR #130, Entry 173); per-epoch resume (PR #137,
Entry 184); the bundle loader choosing the network from the checkpoint's `architecture` field (PR #138,
Entry 186); and the search command, rehearsal and notebook 08 (PR #156, Entry 208). The training cache
held no all-zero clip, so the fallback decision D62 was not needed (Entry 208).

---

## V.3 Step V3 — Training and selection

### V.3.1 Rehearsal and the cut line

Before the search, a rehearsal checked the clean-input transform, determinism (two runs gave identical
histories) and a forced resume (identical to an uninterrupted run) (`v2_search/rehearsal_report.json`,
Entry 240). It also measured one epoch: about 690 s for `cnn-aug` and `crnn`, 719 s for `aasist`. The
worst case for the whole search was 29.5 h against the 95 h left before the deadline, so `aasist` was
**kept**. The cut line (Execution Plan v3.0 §7) allowed dropping it; the decision was taken before
any search result existed.

### V.3.2 The search

Each candidate trained with seed 0 for at most 30 epochs, with early stopping on M (strictly lower,
patience 5) (D49). The free Colab T4 stopped every few hours, so the search ran in ten sessions, from
24 to 29 Nov, rotated between the four members' own accounts, one session at a time, each resuming
from the last epoch. Every handed-over resume state was re-hashed before use, and the final reports
were re-hashed after a Drive remount and again locally (Entry 240). A request to use a second account
belonging to the same person was refused, in line with Colab's terms (Colab FAQ).

### V.3.3 Results (validation)

Val-A EER (%) per condition at each candidate's best epoch, and M, their plain mean
(`v2_search/search_report.json`; M recomputed from the five values, equal):

| Candidate | Clean | Noise 10 dB | Reverb | Opus 16 | Narrowband | **M** | Best epoch |
|---|---|---|---|---|---|---|---|
| `cnn-aug` | 0.30 | 7.91 | 4.55 | 0.45 | 1.34 | 2.91 | 30 of 30 |
| **`crnn`** | 0.15 | 5.82 | 2.27 | 0.45 | 0.91 | **1.92** | 30 of 30 |
| `aasist` | 0.45 | 2.58 | 15.82 | 2.84 | 0.61 | 4.46 | 29 of 30 |

**Selection by code** (D49): the lowest M wins, so `crnn` was selected without the tie rule
(`tie_rule_decided` false, `v2_search/selection_report.json`). `crnn` was then trained with seeds 1
and 2. The bundle seed is the seed with the median M, a typical model rather than the luckiest one
(D11, D49):

| `crnn` seed | M | Best epoch |
|---|---|---|
| 0 | 1.920% | 30 |
| **1 (bundle seed)** | 2.000% | 23 |
| 2 | 2.132% | 27 |

Source: `v2_search/selection_report.json`. The evidence was committed byte for byte (PR #186).

Three readings of the table, all on validation data:

- **Architecture, same data.** `crnn` beat `cnn-aug`, the same training data on the v1 network, by
  about one point of M (1.92% against 2.91%), with one seed each. On this metric, the temporal model
  helped (validation; one seed per candidate).
- **No candidate was best everywhere.** `aasist` was best on noise (2.58%) and narrowband (0.61%) but
  worst on reverberation (15.82%). Why is not tested here.
- **Clean val-A no longer ranks anything.** All three stayed between 0.15% and 0.45% clean; the
  degraded conditions made the difference, which is why D49 chose M.

---

## V.4 Step V4 — `risk-v2` and the v2 FoR test run

### V.4.1 `risk-v2` (validation, on the fit split)

`risk-v2` was fitted for the bundle seed (`crnn` seed 1) on clean val-B with the v1 method unchanged
(Protocol §6, §C.4): Platt calibration with the D44 stop rule, the EER threshold, and the widest
symmetric band deferring at most 10% of val-B; a policy for the bundle seed only (D45). Before
fitting, the runner reproduced the seed's M on CPU exactly (0.019995477159656255) and checked the
val-B cache against Stage 10's known answer (`v2_risk/run_report.json`, notebook 10, 1 Dec, Entry 245).

From `v2_risk/risk_policy.json` (SHA-256 `acd9ed07…cf908`, recomputed) and `diagnostics_report.json`:

| | Value |
|---|---|
| Platt `a`, `b` | 0.97792, −0.70092 |
| Threshold on `p` | 0.56916 |
| Band half-width on `p` | 0.42882, so the band runs from `p` 0.1403 to 0.9980 |
| Deferral on val-B | 132 of 1,329 clips (9.93%), target ≤ 10% |
| EER, ROC-AUC (raw and `p`, identical) | 0.15%, 0.99999 |
| Forced binary errors | 1 false positive, 2 false negatives |
| Three-way on val-B | bonafide 654 authentic / 0 synthetic / 6 uncertain; spoof 0 / 543 / 126 |

As with v1, val-B is not separable (lowest spoof score below the highest bonafide score) and the band
falls mostly on the spoof side: 126 of the 132 deferred clips are spoof. The diagnostics are
descriptive only; none of them was used for a decision (`diagnostics_report.json`, "purpose").

That day the GPU was refused to three of the four accounts, so the run used Khalil's; this was
recorded as a departure from the plan (Entry 245; evidence PR #192).

### V.4.2 The v2 test run: guards and order

The v2 model set (`crnn` seeds 0–2) got its own single FoR test run, with the same split, the same
2,658 clips and the same guards as v1 (§C.5.1), under its own registry claim (D48 (7)). The order made
sure no test number could choose anything: selection on val-A, then `risk-v2` on val-B (merged in
#192), then the run at that merge commit, then F5 built from the `main` that held the results (D48 (7),
D66 condition 2; Stage 11 brief §9.3).

**No hypothesis is tested in this run** (option A, decided 17 Nov before any v2 result, Entry 197).
H1 and H5 are v1 hypotheses; v1 and v2 are compared only in H8 and H9, outside this part. Adding a
comparison here would be a new, unplanned analysis.

The run (1 Dec 2026, run `2f296c29…`, commit `534935f`; Colab T4 runtime 2026.10, Python 3.13.16,
torch 2.11.0+cu130; CPU scoring, two passes) claimed at 17:03:06 UTC and completed at 17:06:34 UTC
with no incident (Entry 248; `stage11_v2_run/run_report.json`, `environment.json`). The report passed 83
of 83 integrity checks (`metrics_report.json`). The test features were byte-identical to v1's
(log-Mel `ac6f1389…`, `run_report.json`, "v1_log_mel_comparison"), so both model sets were scored on
the same input. The registry's first four lines (the v1 pair and this run) hash to `7fde1fae…`; the
v1 pair is unchanged.

### V.4.3 Results (FoR test, in-domain)

All from `stage11_v2_run/metrics_report.json`; intervals as in §C.5.4 (95%, 2,000 resamples, D14
clusters).

- **Score level, bundle seed** (`crnn-v2-seed1`): EER 0.0015, 95% CI [0, 0.0037]; ROC-AUC 0.99999.
  The three seeds' EER: 0.0008 / 0.0015 / 0.0008, mean 0.0010, sample SD 0.0004.
- **Forced binary** at the `risk-v2` threshold: 6 false positives of 1,320 REAL clips (FPR 0.0045,
  CI [0.0015, 0.0084]) and 0 false negatives of 1,338 FAKE clips.
- **Three-way:**

| True class | Authentic | Synthetic | Uncertain |
|---|---|---|---|
| REAL (1,320) | 1,298 | 0 | 22 |
| FAKE (1,338) | 0 | 1,085 | 253 |

The system deferred 10.35% of the clips: 1.67% of REAL and 18.9% of FAKE clips; by subgroup, 16.3% of
FAKE_mp3 and 33.7% of FAKE_other. On the 2,383 clips it answered, it made no error. All six
forced-binary false positives fall inside the band: in three-way, no genuine clip was called
synthetic; those six are shown as uncertain.

---

## V.5 Step V5 — ModelBundle v2 freeze (F5) and hand-over

F5 uses the same layout and hash rule as F4 (D59 (7), §C.6); the loader chooses the network from the
checkpoint's `architecture` field (PR #138, Entry 186). It was built on 1 Dec 2026 with `python -m src.bundle.f5 build`
from `main` at `c022bc8`, the commit that held the v2 test evidence; all 54 checks passed, and the
Drive copy was downloaded again and verified (`v2_bundle/f5_record.json`, Entry 249). **D66 made the
freeze: F5 is the manifest hash** `64d7464e…8ba484` (PR #195), before the Fri 4 Dec cut-off (D48 (4)).

| F5 component | Version | SHA-256 |
|---|---|---|
| Manifest (= F5, D66) | `bundle-v2`, schema 2 | `64d7464e…8ba484` |
| Checkpoint (combined) | `model-v2` (`crnn`, seed 1) | `682c445a…a075e2` |
| — `checkpoint.json` | | `b5cbc521…` |
| — `weights.safetensors` | | `1d0462b8…` |
| Profile | `preprocessing-v1` (unchanged from F4) | `7bd35bfd…` |
| Policy | `risk-v2` | `acd9ed07…` |
| F2 ledger | | `c9fc2e23…` |

Source: `v2_bundle/bundle_manifest.json` (created 2026-12-01T17:46:39Z, commit `c022bc8`); the
manifest hash recomputed from the committed file. The profile and the F2 ledger are the same bytes as
in F4.

**Hand-over.** Iheb (the API) and Khalil (the external run) each verified their own copy and got
`F5 verify OK` (Entry 250, PR #196). Iheb then replaced F4 with F5 in the API (PR #207, Entry 261),
as D48 (5) requires. F4 remained the v1 model set for the external evaluation, which has no accepted
result under D74.

---

## V.6 Discussion and limitations of Track V

### V.6.1 What the selection shows, and what it does not

- **Optimistic by construction.** M comes from copies of val-A, the split that chose the epoch and the
  model. It is a validation result, not a test or external result.
- **One run per candidate.** The losing candidates have no seed variation of their own. The three
  `crnn` seeds spread from 1.92% to 2.13%, less than the gap to `cnn-aug` (2.91%) and `aasist`
  (4.46%). If the other candidates' seed spread is similar, the order is unlikely to be seed noise
  (inference); their spread was not measured and could be larger, so this is not shown. It remains
  one pre-declared run per candidate, not a tuned comparison.
- **The ranking depends on equal weights.** M weighs the five conditions equally, as D49 fixed before
  training. With other weights `aasist`, best on noise and narrowband, could rank differently; no other
  weighting is reported, because choosing one after seeing the table would be choosing the winner.
- **Budget edge** (hypothesis). `cnn-aug` and `crnn` seed 0 reached their best M at epoch 30 of 30,
  `aasist` at 29, so all three may still have been improving. The cap is fixed by D49, and nothing
  was changed because of it.

### V.6.2 The test run sits at the ceiling, as v1 did

The v2 test EERs are one or two clips, like v1's (§C.5.4), and the intervals overlap fully. Under
option A, no v1–v2 difference on FoR is reported as a finding. Whether augmentation and the temporal
model help on other recordings is the question of H8 (DEEP-VOICE) and on unseen noise of H9 (Stage
14). H8 was not established under D74 (invalid external run, no accepted result, no rerun), so there is
no external evidence for v1 or v2; H9 is reported in Stage 14. Track V built the model those tests
need; it does not answer them.

### V.6.3 The uncertain band, again uneven

The band falls on the fakes, as in v1: 126 of 132 deferred val-B clips are spoof, and 18.9% of test
fakes against 1.67% of genuine clips are deferred. On the test split it is also uneven between kinds
of fake: FAKE_other clips are deferred about twice as often as FAKE_mp3 clips (33.7% against 16.3%).
This is descriptive only (inference): no hypothesis covers v2 subgroups at this stage, the subgroup
is small (199 clips), and nothing changes because of it (D57, D48 (5)). The positive side is that the
band caught every forced-binary false positive: the deployed system showed no genuine test clip as
synthetic.

### V.6.4 Process

- **Four accounts, one search.** Running on four people's free Colab accounts made the search
  possible; it relied on per-epoch resume, hashed resume states and re-hashed reports, not on
  bit-identical reruns. GPU determinism was observed in the rehearsal, not promised (D42).
- **Two departures, both recorded.** S was regenerated under the pinned SciPy before use (D64), and
  `risk-v2` ran on one member's account because the GPU was refused to the others (Entry 245). Neither
  changed a rule or a result.
- **No v1 score on S.** v1 was never scored on the selection set, so S cannot say how much
  augmentation helped compared with v1. That comparison was left to H8 and H9 by design; with H8 not
  established (D74), only H9 compares them, on FoR with unseen noise (Stage 14).
