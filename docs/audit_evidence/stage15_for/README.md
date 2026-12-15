# Stage 15: accepted FoR score analysis

Status: computed, awaiting Donia's review and an independent D32 teach-back.
The exports were generated from clean analysis commit
`a3957bb` on Python 3.13.16, NumPy 2.5.3 and Matplotlib 3.11.2.
The full commit is in `calibration_report.json`; `SHA256SUMS.txt` binds the
seven aggregate exports. This README and `.gitattributes` are not generated exports.

Only the two accepted Stage 11 bundle seeds were read. The CSV and JSON sidecars
remain outside Git. Their exact hashes are recorded per model in the report and
were checked against the already committed accepted metrics reports:

| Model | Accepted report | Role |
|---|---|---|
| `cnn-v1-seed0` | [Stage 11 v1](../stage11_run/metrics_report.json) | `cnn_bundle_seed` |
| `crnn-v2-seed1` | [Stage 11 v2](../stage11_v2_run/metrics_report.json) | `v2_bundle_seed` |

Both contain the same 2,658 FoR test clips: 1,338 FAKE and 1,320 REAL.
The reader also checked exact clip IDs, labels, speaker groups, run identity,
frozen manifest and policy hashes, calibrated probabilities, and stored verdicts.
Cross-platform calibration recomputation differed by at most
`1.3877787807814457e-17` (v1) and `2.220446049250313e-16` (v2).
The check permits only `8 * float64 epsilon` absolute error, with zero relative
tolerance. The original hash-verified stored probabilities were used unchanged.

No model, audio, feature cache, checkpoint, external score or registry was read.
No calibration or threshold was fitted. No new model test run was performed.
This is offline reporting on accepted FoR outputs (D31, D41, D45).
D74 excludes external analysis: H3 is not established, and no external RQ4
conclusion is made. Stage 16 subgroup/speaker diagnostics remain separate work.

See [the brief](../../stages/stage15-calibration.md) for conventions,
limitations, reproduction commands and review questions.
