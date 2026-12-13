# Stage 16 — Error analysis on accepted FoR scores (partial draft)

The score-only analysis used the accepted Stage 11 outputs for CNN v1 seed 0,
CRNN v2 seed 1 and baseline-v1. All three represented the same 2,658 FoR test
clips (1,338 spoofed and 1,320 bona fide). The accepted report/file hashes, frozen
manifest membership, labels, D14 groups and decision rules were verified before
counting errors. There was no new model inference, fitting or threshold selection.

| Model | Forced false synthetic | Forced false authentic | Deferred | Wrong / non-deferred |
|---|---:|---:|---:|---:|
| CNN v1 seed 0 | 3 | 0 | 273 | 0 / 2,385 |
| CRNN v2 seed 1 | 6 | 0 | 275 | 0 / 2,383 |
| Baseline-v1 | 0 | 5 | 0 | 5 / 2,658 |

Source for every count:
[error_report.json](../audit_evidence/stage16_for/error_report.json).
Forced-binary errors included deferred clips; deferrals were also reported as
a separate outcome. Non-deferred error rates used only clips with a verdict.
All forced CNN errors fell in the deferred subset on this particular set. The
zero conditional error count did not mean perfect detection: 273/275 clips had
an uncertain outcome, and the observation was limited to the in-domain FoR split.

The [slice CSV](../audit_evidence/stage16_for/error_slices.csv) and JSON reported
REAL, FAKE_mp3 and FAKE_other rows, ten fixed displayed-confidence bins, and
deferred/non-deferred subsets, with their denominators. Confidence followed
FR-06 (`round(max(p,1-p),2)`); thresholds were applied to saved unrounded p,
never reconstructed from confidence. Baseline margins had no confidence bins
because they were not probabilities. Empty denominators were null.

The accepted v1 H5 result was reused, including its original cluster-bootstrap
interval: forced-binary subgroup recall was 1.0 for both FAKE_mp3 and FAKE_other,
so the difference and its 95% interval were 0.0 and [0.0, 0.0]. H5 was not
supported. This did not establish absence of MP3 shortcuts; ceiling performance
and the package's label/MP3-history confounding remained limitations. V2 subgroup
counts were descriptive and did not constitute a new H5 test.

These clean FoR findings addressed the in-domain error consequences of T1,
the subgroup observations for T5, and descriptive confidence/deferral for T6.
They did not establish the external T2 behavior, Stage 14's T3/T4 degradation
behavior, or a T7 pipeline/silence cause. D74 prohibited external score/audio
access and preserved-score analysis. FoR speaker analysis was unavailable:
the package had no verified speaker IDs, and D14 groups/fileN tokens were not
speaker identities (dataset audit §2).

## Frozen-F3 silence and loudness diagnostics

[verified, pending human review] The missing per-clip cues were generated on
2026-12-13 using the unchanged F3 waveform/shortcut functions, pinned profile
and every F2 audio hash. Only FoR train/test waveforms were read, no model was
run. The metadata has 12,404 train and 2,658 test rows. Metadata, full command
logs, runtime and executed notebook were saved before analysis; see the
[provenance and preserved results](../audit_evidence/stage16_for_cues/README.md).

### H7 (v1 only)

REAL train silence cutoffs were q25 = 0 and q75 = 0.05 (the exact float is
recorded in JSON). Inclusive tails retained ties: bottom 612 REAL test clips,
top 341. The frozen v1 forced-binary false-synthetic rates were 1/612 (0.1634%)
and 2/341 (0.5865%), respectively. Top minus bottom was **0.4231 percentage
points**, 95% D14-group bootstrap CI **[-0.3300, 1.4829] percentage points**
(2,000 draws, seed 2026, zero invalid draws). H7 was **not supported**: the
increase was below five points and the interval included zero. This does not
prove silence independence; there were only three v1 REAL errors in total.
An independent vectorized bootstrap reproduced the interval exactly.

Baseline/v2 silence comparisons and FAKE_other score/silence correlations are
descriptive only. The baseline tail rates were both zero with a collapsed
[0,0] interval; that is not proof that its decisions are silence-independent.
The saved JSON contains all descriptive estimates, intervals and denominators.

### D43 (four primary exploratory intervals)

Spearman correlations use saved **raw** CNN logits or baseline margins, within
each class separately. All intervals are reported; no multiplicity correction
or causal interpretation applies.

| Model | Class | n | Spearman rho | 95% CI | CI excludes zero |
|---|---|---:|---:|---|---|
| cnn-v1-seed0 | REAL | 1320 | 0.332478 | [0.285207, 0.381537] | yes |
| cnn-v1-seed0 | FAKE | 1338 | -0.098702 | [-0.151373, -0.046137] | yes |
| baseline-v1 | REAL | 1320 | 0.117831 | [0.065349, 0.169569] | yes |
| baseline-v1 | FAKE | 1338 | -0.003213 | [-0.058654, 0.050695] | no |

All four intervals used 2,000 D14-group draws, seed 2026, with zero invalid
resamples. The positive REAL associations and negative v1 FAKE association are
associations with the frozen score, not evidence of a causal loudness shortcut.
No model, calibration or threshold was changed in response.

Train-derived RMS quartile tables retain every test clip (ties enter the lower
bin). These are descriptive forced-binary FAKE rates; REAL rates are false
synthetic, FAKE rates are recall. Exact cutoffs and unrounded medians/rates are
in the JSON; rounded values below are for presentation only.

| Model | Class | Train RMS quartile | Test n | Median raw score | Forced FAKE rate |
|---|---|---:|---:|---:|---:|
| cnn-v1-seed0 | REAL | 1 | 316 | -14.440210 | 0.000000 |
| cnn-v1-seed0 | REAL | 2 | 370 | -14.261139 | 0.002703 |
| cnn-v1-seed0 | REAL | 3 | 312 | -13.736578 | 0.003205 |
| cnn-v1-seed0 | REAL | 4 | 322 | -12.406898 | 0.003106 |
| cnn-v1-seed0 | FAKE | 1 | 289 | 3.094390 | 1.000000 |
| cnn-v1-seed0 | FAKE | 2 | 343 | 2.051689 | 1.000000 |
| cnn-v1-seed0 | FAKE | 3 | 346 | 2.346165 | 1.000000 |
| cnn-v1-seed0 | FAKE | 4 | 360 | 1.953085 | 1.000000 |
| baseline-v1 | REAL | 1 | 316 | -1.432190 | 0.000000 |
| baseline-v1 | REAL | 2 | 370 | -1.417895 | 0.000000 |
| baseline-v1 | REAL | 3 | 312 | -1.392558 | 0.000000 |
| baseline-v1 | REAL | 4 | 322 | -1.254499 | 0.000000 |
| baseline-v1 | FAKE | 1 | 289 | 1.278038 | 0.993080 |
| baseline-v1 | FAKE | 2 | 343 | 1.344045 | 0.997085 |
| baseline-v1 | FAKE | 3 | 346 | 1.377390 | 1.000000 |
| baseline-v1 | FAKE | 4 | 360 | 1.276231 | 0.994444 |

V2 and other v1 seeds remain descriptive; the other seeds have raw logits only,
so no calibrated probabilities or frozen-policy verdicts were invented for them.
Their full saved correlations are reported without selecting favorable signs.

| Descriptive model | Class | Spearman rho | 95% CI |
|---|---|---:|---|
| crnn-v2-seed1 | REAL | 0.249860 | [0.199280, 0.301576] |
| crnn-v2-seed1 | FAKE | 0.008808 | [-0.044276, 0.060527] |
| cnn-v1-seed1 | REAL | 0.324679 | [0.269911, 0.377686] |
| cnn-v1-seed1 | FAKE | 0.213906 | [0.163408, 0.263459] |
| cnn-v1-seed2 | REAL | 0.262081 | [0.208702, 0.314331] |
| cnn-v1-seed2 | FAKE | -0.052983 | [-0.102358, -0.002143] |

The present work is computationally complete for the available FoR questions;
speaker analysis remains unavailable because FoR has no verified speaker IDs.
T7 gains a bounded silence/loudness association diagnostic, not a causal pipeline
finding. D74 still excludes every external-data conclusion. Donia's content
review and named independent D32 teach-back remain required before acceptance.

The [brief](../stages/stage16-error-analysis.md) and
[guide](../stage16_error_analysis.md) record conventions and reproduction steps.
