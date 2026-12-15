# Stage 16 — frozen-F3 FoR cue evidence

Computed on 2026-12-13; **pending Donia review and independent D32 teach-back**.
No acceptance or closeout is recorded here.

- Metadata generator: clean `16aee086bf0f4d922c67dd5bf2954703865a2d4d`.
- Saved-score analysis: clean `eb649805c5715db23a35e904308813239c148469`.
- Colab CPU runtime 2026.10, Python 3.13.18, dk account; not a D58 T4 scoring run.
- F3 implementation `6e1718547756ef04744ce0b3b1b73bb839920052`; waveform and
  shortcut function matched it, config/fingerprint matched the frozen record.
- 15,062 FoR metadata rows: 12,404 train, 2,658 test. Every source audio hash
  verified before decoding; no model inference or persisted generated F3 waveforms/features. Pinned raw
  FoR files were extracted to temporary Colab storage for the verified reads.
- Metadata CSV SHA-256: `0ed26080ce099fef021feb76c21cade78c7dc79faa2f32caf831d99e95135ba0`.
- Original provenance SHA-256: `657536ea7f4a93f678565e150052b5039cc1647512dd48be151bdd1a14205180`.
- Original report SHA-256: `d41df2e1a585090a96f1159856aa0bca2cb89560c83b5a9d786112402fa72d82`.

[Complete Drive folder](https://drive.google.com/drive/folders/1MW_lpKIt2-WzRsV0axYDzXMlLnEEnF58)
holds metadata, report, exact invocations, start/end times, boot ID, full logs and
[the executed notebook](https://colab.research.google.com/drive/1HCoipZ5oWgXE_3PQuyJDY4Hk5NktBHl1).
Per-clip metadata and source score CSV/sidecars stay outside Git. This directory
contains only aggregate results, metadata provenance and execution evidence.
Both commands exited 0; Drive read-back and downloaded hashes matched.
Colab relevant tests: `371 passed in 11.75s`. The full repository/API/Torch/DB
suite was not rerun; remote CI remains a merge gate. No dependency pins changed.

`independent-verification.json` records independent SciPy Spearman coefficients,
train cutoffs, quartile counts and H7 counts from the accepted local score copies.
An independent vectorized bootstrap reproduced the H7 interval exactly; the
verified REAL groups were all singletons, so cluster draws reduce to row draws.
The test-split D14 groups are not verified speaker identities.

H7 v1 was not supported: top-minus-bottom false-synthetic rate 0.4231 percentage
points, 95% CI [-0.3300, 1.4829] points. This does not prove silence independence.
D43's four primary exploratory intervals are all in `cue_report.json`; CNN v1
REAL and FAKE and baseline REAL intervals exclude zero, baseline FAKE does not.
Association is not causation; no calibration, threshold or model changes follow.
V2 and other-seed diagnostics are descriptive. No external audio, scores, registry
or incident artifact was read or analyzed under D74.

`SHA256SUMS.txt` binds the preserved generated artifacts byte for byte. The prior
[score-only snapshot](../stage16_for/README.md) remains unchanged as history.
