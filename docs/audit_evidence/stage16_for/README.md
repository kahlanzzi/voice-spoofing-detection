# Stage 16: FoR saved-score evidence (partial)

Owner: Khalil. Status: score-only computation complete; H7/D43 metadata and
Donia's review/independent D32 teach-back remain pending.

The clean analysis commit is `b579fb2` (full SHA and runtime in
`error_report.json`). `SHA256SUMS.txt` binds the JSON, CSV and Markdown exports.
The inputs are the hash-verified accepted Stage 11 v1/v2 bundle-seed score pairs
used by Stage 15, plus the accepted Stage 11 `baseline-v1.csv/.json` pair:

- Baseline CSV SHA-256: `b950437b91d8864400f51b8bffd9acde519f6d535a920e0855e73a10b1d3b826`.
- Baseline sidecar SHA-256: `56ffd0d4e333f1ef76d8bf5b25b6a957b8cfecbfd79720a5011b0c5ca8461e3e`.
- Acceptance sources: [v1 metrics](../stage11_run/metrics_report.json) and
  [v2 metrics](../stage11_v2_run/metrics_report.json), pinned by the Stage 15 reader.

Each has the same 2,658 FoR test clips, labels and D14 groups. Model inputs,
policies and predictions are checked before diagnostics. The baseline uses its
accepted D29 raw-score threshold; its margins are never treated as probabilities.
V1 H5 is reused from the accepted metrics report, including its existing CI;
v2 subgroup counts are descriptive, not a new H5 test.

No per-clip data, audio, waveform features or checkpoints are committed. No model,
audio, feature cache, external score or registry was read. No new inference,
calibration, threshold selection or model comparison test was run.

H7 needs F3 per-clip silence fractions and REAL train quartiles; D43 needs F3
per-clip RMS, class-specific train quartiles and the descriptive other-seed raw
score rows. Aggregate Stage 6 AUCs do not contain this information and are not
substitutes. FoR has no verified speaker IDs; D14 groups and fileN are not speakers.
See the [brief](../../stages/stage16-error-analysis.md) and
[guide](../../stage16_error_analysis.md). This is not Stage 16 closeout.


## Later cue-analysis snapshot

The original score-only exports above are unchanged. H7/D43 were subsequently
computed from verified F3 train/test cues; the [separate cue evidence](../stage16_for_cues/README.md)
records the complete run and findings. Stage 16 acceptance is still pending.


## Review clarification (15 December 2026)

The `acceptance` field in the preserved `error_report.json` describes the original
score-only snapshot at `b579fb2`; it predates the later H7/D43 cue analysis and
Donia's 15 Dec review/teach-back. It is not the current workflow status. Do not
rewrite the generated JSON or its checksums to update administrative acceptance.
The later cue results remain in their separate evidence folder, and the actual
review record is linked from the Stage 16 brief. Base update and revised-head
acceptance remain pending after #276 merges.
