# Stage 16: offline FoR error diagnostics

Owner: Khalil. Protocol Ã‚Â§10 / D31 / D41 / D43. Review: Donia.
The FoR score diagnostics and H7/D43 computations are complete for review;
scientific acceptance and the independent D32 teach-back remain pending.
It is stacked on Stage 15 PR #276 and reuses its accepted-input verifier.
Neither stage is accepted merely because the code runs.

## Inputs and reproduction (score-only snapshot)

Use the accepted Stage 11 v1/v2 saved-score pairs outside Git:

- V1: `cnn-v1-seed0.csv/.json`.
- V2: `crnn-v2-seed1.csv/.json`.
- Baseline: `baseline-v1.csv/.json` from the v1 Stage 11 run.

With the existing project Python environment, from a clean committed checkout:

```powershell
python -m src.evaluation.stage16_report --v1-scores C:/evidence/v1/clip_scores --v2-scores C:/evidence/v2/clip_scores --baseline-scores C:/evidence/v1/clip_scores --out C:/evidence/stage16-new
python -m pytest -q tests/evaluation/test_error_analysis.py tests/evaluation/test_stage16_report.py tests/governance
```

No GPU, Colab, model, audio or feature cache is needed. Do not supply external
scores. D74 prohibits accessing or analyzing the preserved external results.
The output must be a new folder outside the repo; existing output is refused.

The Stage 15 reader verifies the accepted report/file hashes, run identity,
exact F2 membership/labels/D14 groups and frozen policy probabilities/verdicts.
Stage 16 verifies the baseline pair against that same accepted v1 report, joins
it to the identical rows, and checks its predictions against the frozen D29
raw-score threshold. Subgroups come only from the frozen manifest join.

## Conventions

- FAKE/spoof is positive. The CNN decision uses saved unrounded calibrated p at
  its frozen threshold. Baseline decisions use raw scores at its frozen D29 threshold.
- Forced-binary false-synthetic = REAL predicted spoof; false-authentic = FAKE
  predicted genuine. All clips, including uncertain ones, enter these counts.
- The separate non-deferred error count excludes stored `uncertain` labels.
  Deferral is reported as its own outcome and never treated as a correct verdict.
- Subgroup rows are REAL, FAKE_mp3 and FAKE_other, with class-specific denominators.
- Confidence bins use FR-06 displayed confidence `round(max(p,1-p),2)` and ten
  fixed equal-width bins `[0,.1), ... [.9,1]`. Lower bins can be empty. This
  grouping never reconstructs p or changes a decision; it is descriptive only.
- Baseline confidence is N/A: an SVM margin is not a probability.
- Empty or single-class denominators produce JSON null, not invented zero rates.
- V1 H5 and its 2,000-resample D14-clustered interval are reused from the
  accepted Stage 11 report. V2 subgroup counts do not test a new H5 hypothesis.

Exports are aggregate JSON, a slice-count CSV, a Markdown summary and checksums.
No clip IDs or individual scores are exported. The JSON records the analysis
commit, runtime, source file hashes, frozen thresholds and pending work.

## Metadata-dependent H7 and D43 (computed; review pending)

Malak confirmed that Stage 6 did not save per-clip cues. The metadata was therefore
generated from pinned FoR train/test audio with the unchanged frozen F3 waveform
and shortcut functions. Its manifest, config, profile fingerprint and source hash
were checked before use. The CSV was saved and re-hashed before analysis; it is
bound to the [execution record](audit_evidence/stage16_for_cues/README.md).
Aggregate Stage 6 AUCs and Stage 1 audit values were not substituted.

H7 requires REAL train-derived silence quartiles, frozen-threshold REAL test
false-synthetic rates in the top/bottom quartiles, the pre-registered difference
and 95% D14-group bootstrap interval (2,000 resamples, seed 2026), plus the
descriptive FAKE_other correlation and baseline comparison. It remains a v1
hypothesis; any v2 extension is descriptive under the current plan.

D43 requires within-class Spearman correlations of raw CNN bundle/baseline
scores with F3 RMS, with four primary exploratory intervals (two models Ãƒâ€” two
classes), invalid-resample counts, and train-derived class-specific RMS-quartile
tables. CNN seeds 1Ã¢â‚¬â€œ2 require their accepted raw-score files for descriptive rows.
There is no causal claim or multiplicity correction and no later model change.
Quartile ties/constant-value and undefined-statistic rules were committed in
`f63b1bb` before cue analysis. No aggregate proxy or inferred cue value was used.

FoR speaker analysis is unavailable because source speaker metadata is absent
(dataset audit Ã‚Â§2). Neither fileN nor D14 near-duplicate groups are speaker IDs.
The report maps each available finding to the limits of T1Ã¢â‚¬â€œT7 rather than
claiming clean FoR diagnostics establish robustness or external generalization.

## Review and branch order

Donia reviews the statistics, threat wording, full cue evidence and disclosed
CPU runtime provenance. A named
reviewer independently answers the brief's D32 questions and records revision,
date/time and corrections before acceptance. Stage 16 remains open.
While #276 is pending, this PR targets its feature branch. After #276 merges,
incorporate its accepted revision, retarget to main, recheck the diff/CI and have
a reviewer merge. These computations do not authorize a closeout without independent review.

## F3 cue export (D43/H7)

Malak confirmed that Stage 6 saved aggregate screens only. Generate the missing
train/test metadata with `python -m src.evaluation.for_cue_metadata --root <FoR-root>
--manifest data/manifests/for2sec_frozen_manifest.csv --config configs/preprocessing.yaml
--out <new-outside-Git-folder>`. This is waveform preprocessing, never inference.
The exporter verifies the F2 manifest and each audio hash before decoding, the
F3 config/fingerprint and frozen waveform/shortcut implementation. It exports
only path/split/label/group, silence fraction and RMS plus a provenance sidecar
and checksums. All 15,062 train/test rows must pass; validation subsets are excluded.
Keep per-clip metadata outside Git. The clean Colab run completed; scientific
acceptance remains pending.
The single-line governance exemption is limited to this frozen-row selection;
any additional test-split scoring request remains a test failure.

### Statistical conventions fixed before cue analysis

H7 uses NumPy linear train-REAL 25th/75th percentiles: bottom includes values
<= q25 and top includes values >= q75. If cutoffs coincide/overlap or either
test tail is empty, the comparison is not estimable (not a negative finding).
D43 uses class-specific linear train quartiles; ties enter the lower bin and
empty bins remain with null rates/medians. Spearman uses average tied ranks;
constant inputs are undefined. Each defined CI uses the existing D14 cluster
bootstrap, 2,000 resamples, seed 2026, 95% percentile intervals; invalid draws
are counted. H7 support requires top-minus-bottom >= .05 and CI lower > 0.
D43 reports all four primary exploratory intervals without multiplicity
correction or causal claims. No threshold or model changes follow these results.

### Verified cue report

After the metadata CSV and its sidecar are durably saved and re-hashed, run
`python -m src.evaluation.stage16_cues --metadata <folder> --metadata-sha256
<provenance.json-digest> --v1-scores <v1-folder> --v2-scores <v2-folder>
--baseline-scores <baseline-folder> --other-scores <v1-folder> --out <new-folder>`.
It verifies exact manifest identities, CSV/sidecar and accepted score hashes.
Only v1 bundle H7 is a hypothesis test. Baseline/v2 silence comparisons and v2
loudness are descriptive. D43 includes seeds 1/2 raw-logit correlations only;
no unapproved calibrated probabilities are invented for the other seeds.
Existing score-only evidence is preserved; per-clip metadata stays outside Git.

## Completed run and result pointers

The [preserved cue evidence](audit_evidence/stage16_for_cues/README.md) records
clean generator/analysis commits, full command arrays, same-session boot ID,
start/end UTC, exit codes, runtime and hashes. The executed notebook and full
15,062-row metadata are on Drive and backed up outside Git. Both commands exited
0; independent download/read-back checks passed. The previous score-only export
is unchanged as a historical snapshot.

H7 v1: top 2/341 versus bottom 1/612 REAL false-synthetic, difference 0.4231
percentage points, 95% CI [-0.3300, 1.4829] points: not supported. D43 reports all
four primary exploratory intervals and class-specific train-quartile tables.
See the [report](report/stage16.md) for every primary value and the descriptive
v2/other-seed results. No model/threshold change follows these findings.

Colab CPU 2026.10/Python 3.13.18 was used for F3 cue generation and saved-score
analysis, not a D58 T4 scoring session. The exact numeric packages are recorded;
no log-Mel/MFCC outputs or fitted models were recomputed. Required remote CI,
Donia's content review and a named independent D32 teach-back still gate merge
and Stage 16 acceptance. Stage 15 #276 remains the stacked dependency.
