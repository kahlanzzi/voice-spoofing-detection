# Stage 14 v2 — frozen F5 FoR robustness

| | |
|---|---|
| **Stage** | 14 — FoR robustness, v2 bundle |
| **Owner** | Malak Ben Salem (D26) |
| **Reviewer** | Donia Mabrouk (Stage 14 consumer): [results review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736237952) and [independent D32 teach-back](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736592901), 15 December 2026; seven answers, no corrections, brief accepted |
| **Status** | V2 accepted after results review and independent D32 teach-back; H9 supported under the predeclared FoR test rule |
| **Date** | Drafted 2026-12-14; accepted 2026-12-15 |
| **Related PRs** | Procedure and approvals #239–#240; D73 #253 and #262; small evidence: see [evidence index](../audit_evidence/stage14_v2/README.md) |

## 1. In one paragraph

Stage 14 v2 applies the same nine predeclared degradations to FoR test clips and scores the frozen F5 CRNN bundle. It reuses Stage 11 v2 clean scores and changes no model, preprocessing or decision threshold. H9 compares F5 with the earlier F4 CNN on the same clips under the preselected 10 dB white-noise condition, using a paired EER difference. The official claim was made on 8 December but not scored then; approved D73 allowed that existing claim to be scored once on 12 December. The stored-score reporter computed support for H9; Donia accepted the result and the brief after an independent D32 teach-back on 15 December ([results review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736237952), [teach-back](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736592901)).

## 2. Inputs → outputs

| | What | Path |
|---|---|---|
| In | Frozen F2 FoR manifest and test audio | Drive paths selected by notebook 12 |
| In | Frozen F5 bundle, Stage 11 v2 clean scores and completed run | Drive; identity recorded in the [claim](../audit_evidence/stage14_v2/bundle-v2/claim.json) |
| In | Frozen F4 CNN's completed v1 10 dB score files | Drive; hashes in the [v1 evidence](../audit_evidence/stage14_v1/README.md) |
| Out | Nine v2 condition score files and a completed registry record | Drive; small [run report](../audit_evidence/stage14_v2/bundle-v2/run_report.json) and [registry copy](../audit_evidence/run_registry.jsonl) |
| Out | Paired H9 report and accepted FoR observation | [H9 JSON](../audit_evidence/stage14_v2/h9_report.json) and [result](../results/stage14_v2.md) |

## 3. How it works

1. Notebook 12 pinned approved commit `56e041e021dc894ae6647b7b335e852ad8de837f` and checked the Colab 2026.10 T4 runtime, the F5 bundle and Stage 11 v2 clean scores.
2. Check mode used only val-A for identity checks and timing; it made no registry claim or test score.
3. The 8 December official session created the single v2 `stage14_robustness` claim, then stopped before scoring. Its claim and nine-line registry state were preserved.
4. After the four-person D73 approval, the attended 12 December session used R1, R5 and R6 to verify that same claim and registry without creating another claim. The other notebook sections remained at the approved commit ([D73 evidence](../audit_evidence/stage14_v2_resume/README.md)).
5. Scoring wrote a once-only marker, applied each of nine conditions before the unchanged F3 feature step, made two CPU scoring passes, saved hashes and completed the registry only after the report was durable ([run report](../audit_evidence/stage14_v2/bundle-v2/run_report.json), D46 (1)).
6. The read-only H9 reporter checked v1 and v2 run and score-file identities, paired clips by stable ID with matching labels and D14 groups, and calculated the bootstrap difference from stored scores. Notebook section 8 saved its [small report](../audit_evidence/stage14_v2/h9_report.json).

## 4. Key decisions

- **D41 and D48 (8):** each model set has one registry claim; Stage 14 reuses Stage 11 clean scores.
- **D50 / H9:** compare F5 and F4 at 10 dB white noise, a held-out family for v2, using the predeclared paired EER rule.
- **D46 (1) and D58:** make two CPU passes in the reviewed T4 runtime; preserve the frozen environment.
- **D73:** score the intact 8 December v2 claim once in a second session; never delete it or make a replacement claim.
- **D32:** independent results review and teach-back precede brief acceptance.

## 5. Evidence

- [verified] The [claim](../audit_evidence/stage14_v2/bundle-v2/claim.json) binds run `ddd491a56944400e9f102ba029dd8a35`, code commit `56e041e021dc894ae6647b7b335e852ad8de837f` and the [four-person approval record](../audit_evidence/stage14_v2_approval.json).
- [verified] The [run report](../audit_evidence/stage14_v2/bundle-v2/run_report.json) records nine conditions and 2,658 test clips (1,320 REAL, 1,338 FAKE), two CPU passes, frozen F5 artifact SHA-256 `682c445a1d93e1c9933e91204e515e9b1be4fbdeabad6e1d95b2db5f55a075e2`, and `environment_same_as_claim: true`.
- [verified] The [evidence index](../audit_evidence/stage14_v2/README.md) records the 12 December session and Donia's passed stored-file review. The [hash ledger](../audit_evidence/stage14_v2/SHA256SUMS.txt) names every committed small record; the registry has ten lines and SHA-256 `1ecb3eee1e8deb66fe8fbdb82714df55b5d067b4075800fa70148b31b71c8810`.
- [verified] The [H9 report](../audit_evidence/stage14_v2/h9_report.json) computes v1 EER 0.2325757576, v2 EER 0.0825757576, gain 0.1500 and paired 95% interval [0.1312755231, 0.1665463836]. It records `h9_supported: true`; Donia's [results review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736237952) accepted the figures and interpretation, and her [independent D32 teach-back](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736592901) accepted the brief with no corrections.

## 6. Limitations

- The stored-file integrity review, results review and D32 teach-back are separate records; their acceptance does not expand H9 beyond its predeclared FoR test comparison.
- The primary H9 comparison is one FoR degradation, not a general robustness or real-world performance guarantee. Other conditions are descriptive and remain in the metrics report.
- F4 and F5 are frozen, distinct model bundles. The observed gap does not isolate augmentation as a causal mechanism.
- The Stage 13 external run has no accepted result under D74. This FoR analysis cannot substitute for external validation.
- Per-clip scores stay on Drive. The official claim and score cells must not be rerun.

## 7. Questions for the D32 teach-back

1. **What is H9's primary comparison?** F4 CNN versus F5 CRNN degraded EER on the same FoR test clips at white Gaussian noise, 10 dB; the paired gain is v1 minus v2.
2. **What would count as support?** A gain of at least 0.05 absolute with a paired 95% interval wholly above zero, using 2,000 D14-group resamples and seed 2026.
3. **What did the reporter compute?** Gain 0.1500, interval [0.1313, 0.1665], and `h9_supported: true`; Donia accepted the result after review on 15 December.
4. **Why was there a second session?** The 8 December claim completed without scoring. D73 approved scoring that existing claim once after its bytes and registry were checked; there was no new claim.
5. **Were clean scores recomputed or thresholds changed?** No. Stage 11 v2 clean scores and both frozen bundles were reused.
6. **Why is this not proof about external voices?** The paired comparison uses only FoR test audio under one synthetic degradation; Stage 13 has no accepted external result.
7. **Where are the clip scores?** On Drive only; Git contains small reports, registry copy and hashes.

## 8. How to verify

Read the [hash ledger](../audit_evidence/stage14_v2/SHA256SUMS.txt), the [run report](../audit_evidence/stage14_v2/bundle-v2/run_report.json), the [H9 report](../audit_evidence/stage14_v2/h9_report.json) and the completed registry record. Confirm that the two H9 run IDs and score hashes match the corresponding run reports. The [results review](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736237952) and [D32 teach-back](https://github.com/kahlanzzi/voice-spoofing-detection/pull/285#issuecomment-7736592901) record human acceptance. **Do not rerun the once-only official notebook cells.**
