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
