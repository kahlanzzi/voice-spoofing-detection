# Stage 14 v2 — read-only preflight for review

**Owner:** Malak Ben Salem. **Status:** preparation only; no Stage 14 v2 claim or FoR test
audio read. This is the first review unit for the later v2 robustness run in Protocol §9,
D41, D48 (8), D50 (3) and H9.

`python -m src.evaluation.stage14_v2_check` accepts only a `check` operation. It has no
claim, score, output-folder or test-audio-root argument. It reads the F2 manifest metadata,
the completed Stage 11 v2 registry and report, the Stage 11 v2 bundle-seed clean scores,
the frozen F5 bundle/record, and the pinned runtime/config files. It writes nothing.

The check requires the exact three-seed v2 Stage 11 model set, its completed run ID,
the `v2_bundle_seed` role, exact clean CSV and sidecar hashes, F2 rows, the F5 checkpoint
and F3 profile hashes, the committed F5 and Stage 11 v2 records, the unchanged nine-condition
grid, and the reviewed 2026.10 T4/FFmpeg pins. It refuses a registry that already contains
a Stage 14 v2 claim for the bundle model.

This does **not** authorize running Stage 14 v2. The claim/score procedure, H9 comparison
with the existing v1 scores, exact approved commit and team review must be prepared and
accepted before a once-only official run. Registry writers must not overlap the Stage 13
session. H6 remains a v1-only hypothesis; for v2, white Gaussian noise is an unseen
training family, MP3 is a seen family at unseen bitrates, and bandwidth is a seen family.

## Proposed official procedure — for review, not execution

This section fixes the intended hand-off for the next implementation PR. It does not add
a claim or score command, create an approval record, or authorize FoR test access.

1. Pin one full, reviewed code commit and the corresponding notebook. On the actual Colab
   2026.10 Tesla T4 session, verify Python, torch, CUDA, FFmpeg, F2, F3, F5, the Stage 11
   v2 clean-score pair and the current append-only registry. Run the read-only v2 check
   before any official operation. A val-A-only timing pass must size the attended session.
2. Before the claim, obtain the team's exact-commit review of the runner, notebook,
   invocation, nine-condition configuration, H9 calculation and approval record. Confirm
   that no other registry writer is active and that the registry has no Stage 14 v2 key.
   The approval record must contain actual review references, never placeholders.
3. In the official session, make **one** `stage14_robustness` claim for the single frozen F5
   bundle-seed model ID. Preserve the resulting started record and claim on Drive; flush,
   remount and verify their bytes before scoring. The scoring-started marker must be
   created exclusively before the first test waveform is decoded. An interrupted or
   failed claim is not retried without a new team decision.
4. Reuse the matching Stage 11 v2 bundle-seed clean scores. For each of the nine frozen
   conditions, apply the degradation to the verified 16 kHz waveform before unchanged
   F3 preprocessing, score the frozen F5 model twice on CPU, require identical raw score
   bytes, and store per-clip scores with clip ID, label, D14 group, model and artifact
   identity. Re-read each stored score pair before calculating paired metrics. Do not
   fit, change thresholds, recalibrate, select a model or make a second clean pass.
5. Complete the registry record only after all nine condition folders, their feature
   and score hashes, metrics report and run report are durable. Flush and remount Drive,
   then verify the run ID, approved commit, model ID, nine conditions and registry
   hash/line count. Copy only small permitted records to a reviewed evidence PR; leave
   audio, features, checkpoints and per-clip scores on Drive.

## H9 calculation and reporting contract

H9 compares the frozen F5 bundle seed with the frozen F4 CNN bundle seed at
`white_gaussian_noise_10db` on the **same FoR test clips**. Verify the existing v1
completed run and the v1 degraded per-clip score hashes against its committed run
report; never score v1 again. Verify the v2 completed run and score hashes in the
same way. Pair the two degraded files by stable clip ID and require matching labels
and D14 groups. Calculate each model's degraded EER and the paired difference
`EER_v1 - EER_v2`. Use 2,000 D14-group bootstrap resamples with seed 2026 for a
95% percentile interval on that difference, retaining invalid-resample counts.
H9 is supported only if the v2 EER is at least **0.05 absolute** below v1 and the
paired difference interval has a lower bound above zero. Report the values
and outcome regardless of support. Do not infer H9 from separate model intervals or
from clean-to-degraded changes. Preserve H4's v2 clean-to-severe comparisons and
the seen/unseen family labels in the report; H6 is v1-only.

## Remaining review gates

- Implement and test a v2-only claim/score runner, official notebook and stored-score
  H9 reporter. Keep the read-only check as the first gate and reject any prior claim.
- Have a teammate review the exact command paths, durable claim sequence, interruption
  behavior, score/hash verification, paired H9 formula and evidence-copy list.
- Record the observed val-A timing and the exact-commit approvals before scheduling
  the official session. Do not overlap another registry writer, including Stage 13.

The v2-only runner draft is `python -m src.evaluation.stage14_v2_run`. Its `check`
command remains read-only. `claim` checks F5 and Stage 11 v2 identities, the CPU
scoring pins, the current registry and a four-person approval record bound to the exact
commit; it does not read FoR test audio. It writes one started registry claim and
`claim.json` to a new output folder. After a Drive flush/remount and byte check,
`score` verifies that exact started claim, creates `scoring_started.json` before
reading test waveforms, and refuses any retry. It scores each condition twice on CPU,
re-reads each score pair, and completes the registry only after the nine-condition
report is durable. The approval record must use scope `stage14_v2_official`,
`h9_definition: paired_white_gaussian_noise_10db_eer_v1_minus_v2`, the exact
`approved_commit`, and real references for Donia, Iheb, Khalil and Malak.
This draft needs CI and human review; it is not authorization to claim or score.

The separate `python -m src.evaluation.stage14_v2_timing` command is a candidate for
that val-A timing gate. It runs the read-only F5/Stage 11 check first, selects only F2
`val-A` rows, times one `low_pass_3400hz` condition and two CPU score passes, and prints
an estimate without writing a claim or score file. Its actual Colab output remains to
be reviewed before an official session is scheduled.

## Notebook and H9 reporting preparation

`notebooks/12_stage14_v2_for_test.ipynb` defaults to `MODE = 'check'`. Its check path
clones an exact reviewed commit, asserts the 2026.10 T4 runtime, verifies F5 and the
Stage 11 v2 stored clean scores, extracts only FoR val-A, and prints the one-condition
timing estimate. The official cells are guarded by `MODE == 'official'`. They require
the merged four-person approval record for the exact commit, create one v2 claim in
`processed/metadata/stage14/v2/run/bundle-v2/`, flush and remount Drive to verify the
claim and registry bytes, score once, then check the completed record. The official
notebook and command sequence require human review before they are used.

`python -m src.evaluation.stage14_v2_report` is a read-only stored-score H9 reporter.
It verifies the Drive v1 run report against the committed v1 report, both completed
registry records and claim hashes, the nine-condition report identities, and the
10 dB CSV/sidecar hashes before pairing rows. It reports the v1 and v2 degraded EERs,
the paired group-bootstrap gain and interval, invalid resamples, and the H9 outcome.
It has no audio-root argument and never scores a model. Its output is a small record
for the results evidence PR. The notebook writes that small JSON once under the v2
metadata folder, flushes and remounts Drive to verify its bytes. Per-clip scores remain
on Drive.

The observed T4 timing, exact-commit approval references, non-overlapping registry
window, and official run are still pending. Do not create a placeholder approval JSON
or run the official cells while those gates remain open.
