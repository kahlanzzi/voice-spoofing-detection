# Stage 14 v1 — FoR robustness

| | |
|---|---|
| **Stage** | 14 — FoR robustness, v1 model sets |
| **Owner** | Malak Ben Salem |
| **Reviewer(s)** | Donia Mabrouk (Stage 14 reviewer): results reviewed and approved in person on 2026-12-05 (reported by Malak); D32 teach-back on 2026-12-05, all six §7 questions answered without the author, brief accepted with no corrections (Entry 274). Iheb Zemzemi and Khalil Dridi are listed for review, with no outcome recorded |
| **Status** | v1 accepted (D32 teach-back, Entry 274); Stage 14 stays open for v2 (H9) |
| **Date** | 2026-12-04 |
| **Related PRs** | Runner and approval record: #208 and #209; evidence: #211 |

## 1. In one paragraph

Stage 14 checks how the frozen v1 baseline and F4 CNN bundle seed behave when
FoR test recordings undergo the nine predeclared degradations. It reuses Stage 11
clean scores, applies each condition to the same test clips and scores each frozen
model twice on CPU. The primary H6 question asks whether a 3.4 kHz bandwidth
limit raises the F4 bundle's forced-binary false-synthetic rate on REAL clips.
The official test access was a once-only run after the all-four approval record.
The observed output is available for team review; no model or policy was changed.

## 2. Inputs → outputs

| | What | Path |
|---|---|---|
| In | Frozen F2 FoR manifest and test clips | Drive, referenced by notebook 11 |
| In | Stage 11 clean scores and completed registry record | `processed/metadata/stage11/` on Drive |
| In | Baseline artifact, F4 bundle, preprocessing and robustness config | Reviewed commit and frozen Drive artifacts |
| Out | Two separate completed Stage 14 runs, each with nine condition score folders | `processed/metadata/stage14/v1/run/` on Drive |
| Out | Small claims, environments, reports and hashes | `docs/audit_evidence/stage14_v1/` |
| Out | Append-only registry update | `docs/audit_evidence/run_registry.jsonl` |
| Out | Observed H6 result and limitations | `docs/results/stage14_v1.md` |

## 3. How it works

1. Notebook 11 pins the approved code commit and validates the T4 2026.10 runtime.
2. Read-only preflights verify the frozen inputs and reused Stage 11 clean scores.
3. The check-mode val-A timing estimate sizes the attended official session.
4. The official mode extracts only the permitted FoR test split.
5. The baseline model set is claimed, durably remounted and scored, then the F4 CNN bundle seed is claimed and scored separately.
6. Each degradation is applied to the decoded 16 kHz waveform before feature extraction and two-pass CPU scoring.
7. The runner writes condition hashes, paired metrics and completed registry records.
8. Notebook section 9 reads back and hashes the saved metrics and registry; this PR copies only the permitted small records.

The detailed gates and formulas are in `docs/stage14_robustness.md` and the frozen
experimental protocol.

## 4. Key decisions

- **D41:** distinguish Stage 14 robustness claims from Stage 11 clean scoring in the append-only registry.
- **D46 (8):** one official test access; an interrupted claim is not casually retried.
- **D58:** use the reviewed Colab T4 runtime and fixed dependencies.
- **H6:** evaluate the forced-binary REAL false-synthetic rate at the frozen F4 threshold; three-way rates are descriptive.

## 5. Evidence

- [verified] Both model sets have completed registry records at approved commit `579a79eb737021b1c89ca2c7156c541ecdb786ea`; copied registry: 8 lines, SHA-256 `e62dbaa3d70f5b0991e39c9cd89ff3541f628e5741750293aa889e6602679077`.
- [verified] Baseline run `9a83250e224b498c9548a4e970e1457f`; metrics SHA-256 `612c4bf393f5041447a5b5b3dd40acea44a4ff73da2bc9084768775d6ddac752`.
- [verified] F4 CNN run `ef6badc0b1434185bc459f3031383ef2`; metrics SHA-256 `ef8688a5cec281fc247fd4ea4447b0ace69dcda7a6b622064d37e3eaf74564f4`.
- [verified] H6: forced-binary REAL false-synthetic rate `0.0022727272727272726` clean and `0.0015151515151515152` at 3.4 kHz; generated report says `h6_supported: false`. Source: `docs/audit_evidence/stage14_v1/bundle-v1/metrics_report.json`.
- [verified] The 12 model records and the updated registry are listed with local SHA-256 in `docs/audit_evidence/stage14_v1/SHA256SUMS.txt`. The two metrics and registry hashes match notebook section 9.

## 6. Limitations

- These FoR test results do not establish performance on DEEP-VOICE or other external data.
- H6's confidence interval includes zero, and `h6_supported: false` is the generated report's conclusion for this frozen run. Donia's results review was reported in person on 2026-12-05; her D32 teach-back on the same day accepted the brief (Entry 274).
- The evidence PR contains file hashes for per-clip condition scores, not the score files themselves. Reviewers with Drive access can inspect them there.
- The once-only run must not be repeated to improve or reinterpret the observed outcome.

## 7. Questions the professor may ask

1. **Why two runs?** D41 gives the baseline and CNN bundle separate model sets and registry claims.
2. **Was the threshold tuned on test?** No. H6 uses the previously frozen F4 threshold.
3. **What is the primary H6 measure?** Change in the forced-binary false-synthetic rate on REAL clips under the 3.4 kHz limit.
4. **Did H6 receive support?** The generated report records `h6_supported: false`; Donia approved the results review and accepted the brief after the D32 teach-back (Entry 274).
5. **Are all nine conditions preserved?** Yes, the reports list nine conditions and each condition's score and feature hashes.
6. **Where are the clip scores?** On Drive only; they are excluded from Git.

## 8. How to verify

Verify the committed small files against `SHA256SUMS.txt`, compare the two
metrics and registry hashes with notebook section 9, and check that the registry
contains a started/completed pair for each run ID. Review the nine condition
metrics and H6's forced-binary rate in the exact reports. **Do not rerun the
official claim or score cells**: they are once-only operations.
