# Stage 14 v2 — FoR test robustness observation

**Status:** computed by the stored-score reporter; Donia passed the stored-evidence review on 12 December 2026. Results review and the independent D32 teach-back are pending, so H9 is **not accepted**.
**Official code commit:** `56e041e021dc894ae6647b7b335e852ad8de837f`.
**Sources:** [H9 report](../audit_evidence/stage14_v2/h9_report.json), [v2 run report](../audit_evidence/stage14_v2/bundle-v2/run_report.json), [v2 metrics](../audit_evidence/stage14_v2/bundle-v2/metrics_report.json), [v1 evidence](../audit_evidence/stage14_v1/README.md), [hash ledger](../audit_evidence/stage14_v2/SHA256SUMS.txt).

## Predeclared H9 comparison

H9 (D50) asks whether the frozen F5 `crnn-v2-seed1` has at least **0.05 absolute lower EER** than the frozen F4 `cnn-v1-seed0` on the **same FoR test clips** under `white_gaussian_noise_10db`, a family not used in v2 training. The lower bound of the paired 95% D14-group bootstrap interval for `EER_v1 − EER_v2` must also exceed zero. The comparison uses 2,000 resamples with seed 2026 and is reported regardless of outcome ([H9 register row](../decisions/README.md), [method](../stage14_v2_preflight.md)).

| Stored-score measure | Value |
|---|---:|
| Paired FoR test clips / D14 groups | 2,658 / 2,658 |
| F4 CNN degraded EER | 0.2325757576 |
| F5 CRNN degraded EER | 0.0825757576 |
| Paired EER gain, v1 minus v2 | 0.1500000000 |
| Paired 95% interval | [0.1312755231, 0.1665463836] |
| Invalid resamples | 0 of 2,000 |

The [generated H9 report](../audit_evidence/stage14_v2/h9_report.json) records `h9_supported: true`: its computed gain exceeds 0.05 and its paired lower bound is positive. This is the reporter's output **pending results review and D32 acceptance**. It is a comparison under one predeclared condition, not a claim about deployment or external data. V1's family label is `training_family_not_assumed`; v2's is `unseen_training_family` in the report.

For F5 alone, the [v2 metrics report](../audit_evidence/stage14_v2/bundle-v2/metrics_report.json) records clean EER 0.0015151515 and 10 dB noise EER 0.0825757576, an increase of 0.0810606061 with a paired 95% interval [0.0707866723, 0.0923486885]. That clean-to-degraded description does not replace H9's **between-model, degraded-score** comparison. The other eight condition metrics are preserved in the same metrics report.

The once-only v2 run used the existing 8 December claim `ddd491a56944400e9f102ba029dd8a35` under approved D73. Scoring completed on 12 December without another claim. The run report records nine conditions, 2,658 clips (1,320 REAL; 1,338 FAKE), two CPU passes and `environment_same_as_claim: true`. The ten-line registry SHA-256 is `1ecb3eee1e8deb66fe8fbdb82714df55b5d067b4075800fa70148b31b71c8810`. Per-clip scores remain on Drive. No rerun or new threshold is authorized by this observation.
