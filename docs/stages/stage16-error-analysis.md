# Stage 16 — FoR error analysis (partial)

| | |
|---|---|
| **Owner** | Khalil Dridi (D26) |
| **Reviewer** | Donia Mabrouk; independent D32 teach-back pending |
| **Status** | Draft: score-only results computed; H7/D43 pending metadata |
| **Date** | 2026-12-13 |
| **Dependency** | Stacked on Stage 15 #276; accepted Stage 11 scores are the data source |

## 1. In one paragraph

This stage describes where the frozen systems made mistakes on accepted FoR test
outputs. The current part separates false-synthetic and false-authentic errors,
subgroups, confidence bins and deferral. It reuses accepted scores and thresholds
without running any model again. The v1 H5 result is reused from the accepted
Stage 11 report. H7 silence and D43 loudness analyses still need per-clip F3
metadata. No external result is accessed or interpreted under D74.

## 2. Inputs → outputs

| | Artifact | Path/source |
|---|---|---|
| In | Accepted CNN v1 seed 0, CRNN v2 seed 1 and baseline-v1 CSV/sidecars | Outside Git, the accepted Stage 11 folders |
| In | Accepted reports, F2 manifest, frozen risk policies | Same hash-pinned verifier as [Stage 15](../stage15_calibration.md) |
| Pending | Train/test F3 silence fraction and RMS, with provenance | Requested from Malak; no replacement data invented |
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
8. Export aggregates from a clean commit; leave missing cue/speaker evidence explicit.

## 4. Key decisions and why

- **D29, D2:** retain the frozen baseline threshold and CNN risk policies.
- **D31/D41/D45:** use saved Stage 11 outputs; no new test run or fitted calibration.
- **D57 / H5:** subgroup recall uses forced-binary denominators; reuse the accepted result/CI.
- **H7 / D43:** train-derived cue boundaries and D14-clustered uncertainty; currently pending.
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
V2 subgroup observations remain descriptive. H7/D43 have no result yet.

## 6. Limitations and threat mapping

- T1: in-domain FoR false-authentic counts only; absent speaker metadata limits generalization.
- T2: no accepted external evidence under D74; no voice-conversion claim.
- T3/T4: clean outputs do not establish degradation or narrowband behavior; Stage 14 owns that evidence.
- T5: H5 is a subgroup association check, not proof of how the detector works.
- T6: displayed-confidence/deferral slices are descriptive in-domain counts; no external-shift conclusion.
- T7: silence-related interpretation awaits H7 cues; no pipeline cause is inferred.
- D43 loudness results, other-seed descriptive rows, content review and independent D32 are pending.

## 7. Questions the professor may ask

1. **Why no new model run?** Stage 11 saved the accepted per-clip outputs for later reporting under D31/D41.
2. **Is an uncertain response an error?** It is a separate outcome. Forced-binary errors still include all clips; conditional non-deferred errors use a different denominator.
3. **Do zero non-deferred errors mean perfect detection?** No. The CNN policies abstained on 273/275 clips, and the observation is limited to this FoR split.
4. **How are confidence bins formed?** FR-06 displayed confidence, rounded to two decimals, in ten fixed equal-width bins. Verdicts still use unrounded p.
5. **What did H5 establish?** Its pre-registered difference was not supported; that does not prove there are no MP3 artifacts.
6. **Why no per-speaker table?** FoR has no verified speaker metadata. Duplicate groups and fileN tokens cannot substitute for it.
7. **Why are H7/D43 pending?** Saved scores alone lack F3 silence/RMS values and the train-derived quartile boundaries they require.

Reviewer record: pending. Author-drafted answers are not an independent D32
teach-back. Record reviewer, date/time, revision, answers and corrections before acceptance.

## 8. Verification

See the [exact commands and input checks](../stage16_error_analysis.md).
The unit tests use synthetic rows; aggregate evidence tests recheck hashes,
class totals, slice totals and explicit pending status. No audio is needed.
The score-only stage remains incomplete until H7/D43 evidence is available,
reviewed and reported, with any unavoidable limitation explicitly accepted.
