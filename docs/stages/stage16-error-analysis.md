# Stage 16 — FoR error analysis (review draft)

| | |
|---|---|
| **Owner** | Khalil Dridi (D26) |
| **Reviewer** | Donia Mabrouk; independent D32 teach-back recorded 15 Dec |
| **Status** | Content reviewed; merged Stage 15 incorporated; final review/CI pending |
| **Date** | 2026-12-13 |
| **Dependency** | Stage 15 #276 merged at `15ad368`; accepted Stage 11 scores are the data source |

## 1. In one paragraph

This stage describes where the frozen systems made mistakes on accepted FoR test
outputs. The current part separates false-synthetic and false-authentic errors,
subgroups, confidence bins and deferral. It reuses accepted scores and thresholds
without running any model again. The v1 H5 result is reused from the accepted
Stage 11 report. H7 silence and D43 loudness analyses now use newly generated, hash-verified F3
metadata from pinned FoR train/test audio, with no model inference. No external result is accessed or interpreted under D74.

## 2. Inputs → outputs

| | Artifact | Path/source |
|---|---|---|
| In | Accepted CNN v1 seed 0, CRNN v2 seed 1 and baseline-v1 CSV/sidecars | Outside Git, the accepted Stage 11 folders |
| In | Accepted reports, F2 manifest, frozen risk policies | Same hash-pinned verifier as [Stage 15](../stage15_calibration.md) |
| In | Train/test F3 silence fraction and RMS, with provenance | Generated from the frozen F3 waveform; [record](../audit_evidence/stage16_for_cues/README.md) |
| Out | Aggregate counts, slice CSV, source hashes and limitations | [stage16_for](../audit_evidence/stage16_for/README.md) |
| Out | Reproduction guide and report draft | [guide](../stage16_error_analysis.md), [report](../report/stage16.md) |

## 3. How it works, step by step

1. Verify accepted v1/v2 saved outputs, policies and exact frozen FoR membership.
2. Verify the baseline pair hashes, identity and D29 predictions on identical rows.
3. Join F2 subgroups by clip path, keeping every accepted test row.
4. Count forced-binary errors on unrounded p (baseline: raw margin).
5. Separately count deferrals and errors among non-deferred verdicts.
6. Report the fixed subgroup and FR-06 displayed-confidence slices.
7. Reuse accepted H5 evidence and map observations to threat-model limits.
8. Generate F3 cues with every source hash checked; save/re-hash metadata before analysis.
9. Compute pre-registered H7/D43 with train-only quartiles and D14 intervals.
10. Preserve full commands, outputs and checksums; leave unavailable speaker evidence explicit.

## 4. Key decisions and why

- **D29, D2:** retain the frozen baseline threshold and CNN risk policies.
- **D31/D41/D45:** use saved Stage 11 outputs; no new test run or fitted calibration.
- **D57 / H5:** subgroup recall uses forced-binary denominators; reuse the accepted result/CI.
- **H7 / D43:** train-derived cue boundaries and D14-clustered uncertainty; computed, review pending.
- **D14:** duplicate groups are not speakers; speaker independence is not established.
- **D74:** no external audio/score analysis or new external conclusions.
- **D32:** review and independent teach-back are required before stage acceptance.

## 5. Evidence

[verified, pending review] Every value below comes from
[error_report.json](../audit_evidence/stage16_for/error_report.json), generated
at clean commit `b579fb2` (full SHA in the JSON). Each model has 2,658 clips,
1,338 FAKE and 1,320 REAL.

| Model | Forced false synthetic | Forced false authentic | Deferred | Wrong / non-deferred |
|---|---:|---:|---:|---:|
| CNN v1 seed 0 | 3 | 0 | 273 | 0 / 2,385 |
| CRNN v2 seed 1 | 6 | 0 | 275 | 0 / 2,383 |
| Baseline-v1 | 0 | 5 | 0 | 5 / 2,658 |

The JSON and [slice CSV](../audit_evidence/stage16_for/error_slices.csv) include
every subgroup/confidence/deferral denominator. All forced CNN errors occur in
the deferred subset on this set. Zero errors among the remaining clips is
conditional on abstention; it is not perfect recognition or a guarantee.

V1 H5 was **not supported** in the accepted Stage 11 report: forced-binary recall
was 1.0 in both FAKE_mp3 and FAKE_other; difference 0.0, 95% CI [0.0, 0.0].
The collapsed interval is reported, not hidden. This does not prove absence of
MP3 shortcuts, especially with ceiling recall and dataset confounding.
V2 subgroup observations remain descriptive.

[verified, pending review] H7/D43 ran from clean analysis commit `eb64980` after
metadata read-back. H7 v1: top 2/341 versus bottom 1/612 REAL false-synthetic;
difference 0.4231 percentage points, 95% CI [-0.3300, 1.4829] points, so not
supported. D43's v1 REAL/FAKE and baseline REAL intervals exclude zero; baseline
FAKE does not. All four primary intervals and quartile denominators are reported
in [the report](../report/stage16.md), with v2 and seeds 1/2 descriptive only.
These are exploratory associations, not causal shortcuts or grounds for tuning.
The [cue evidence](../audit_evidence/stage16_for_cues/README.md) preserves runtime,
source/metadata hashes and exact invocations. Relevant Colab checks passed:
`371 passed in 11.75s`. Metadata and reports passed independent read-back;
SciPy coefficients/counts and a separate H7 bootstrap matched. The full API,
Torch and database suite was not repeated for this FoR component; CI remains a gate.

## 6. Limitations and threat mapping

- T1: in-domain FoR false-authentic counts only; absent speaker metadata limits generalization.
- T2: no accepted external evidence under D74; no voice-conversion claim.
- T3/T4: clean outputs do not establish degradation or narrowband behavior; Stage 14 owns that evidence.
- T5: H5 is a subgroup association check, not proof of how the detector works.
- T6: displayed-confidence/deferral slices are descriptive in-domain counts; no external-shift conclusion.
- T7: H7/D43 describe bounded FoR associations; no pipeline cause is inferred.
- D43 loudness and other-seed rows are computed; content review and independent D32 are recorded below, while the base update and revised-head acceptance remain pending.

## 7. Questions the professor may ask

1. **Why no new model run?** Stage 11 saved the accepted per-clip outputs for later reporting under D31/D41.
2. **Is an uncertain response an error?** It is a separate outcome. Forced-binary errors still include all clips; conditional non-deferred errors use a different denominator.
3. **Do zero non-deferred errors mean perfect detection?** No. The CNN policies abstained on 273/275 clips, and the observation is limited to this FoR split.
4. **How are confidence bins formed?** FR-06 displayed confidence, rounded to two decimals, in ten fixed equal-width bins. Verdicts still use unrounded p.
5. **What did H5 establish?** Its pre-registered difference was not supported; that does not prove there are no MP3 artifacts.
6. **Why no per-speaker table?** FoR has no verified speaker metadata. Duplicate groups and fileN tokens cannot substitute for it.
7. **What did H7/D43 require?** Newly generated, hash-verified F3 silence/RMS metadata and train-only boundaries; they are now computed, with human review pending.

Reviewer record: Donia Mabrouk, 2026-12-15 at 15:00 Tunis, orally and without
asking the author, on this brief at `810beb7f499f768dddc8c535ce0ebc6280876d2c`.
She stated that she independently answered all seven section 7 questions and all
three cue-analysis questions correctly, with no corrections to the brief.
The topics included saved-score reuse, deferral/error denominators, conditional
non-deferred accuracy, displayed confidence, H5, absent speaker IDs and H7/D43
methods/results. This is her reported record, not a verbatim transcript.
[Direct independent D32 record](https://github.com/kahlanzzi/voice-spoofing-detection/pull/277#issuecomment-7736030435).
[Content review and remaining revisions](https://github.com/kahlanzzi/voice-spoofing-detection/pull/277#issuecomment-7735989619).

## 8. Verification

See the [exact commands and input checks](../stage16_error_analysis.md).
The unit tests use synthetic rows; aggregate evidence tests recheck hashes,
class totals, slice totals and explicit pending status. No audio is needed.
FoR computations and their evidence are available. Revised-head acceptance and merge remain pending after the PR base is changed
to main and required CI passes; unavailable speaker analysis stays disclosed.

### Cue-analysis review additions

- Explain why train/test FoR waveform cue extraction was needed while no new model
  inference was allowed, and identify the preserved metadata/report hashes.
- Reconstruct H7's 1/612 and 2/341 rates and why the interval/5-point rule does not
  support H7, without claiming proof that silence cannot affect the model.
- Name all four D43 primary intervals and distinguish them from descriptive v2
  and other-seed results; explain why neither association nor non-association
  authorizes a new model, threshold or calibration.

Donia's independent teach-back of these three additions is recorded above. No
assistant-written response is represented as her verbatim answer; the record
cites her own direct statement.
