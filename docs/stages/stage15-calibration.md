# Stage 15 — FoR calibration analysis

| | |
|---|---|
| **Stage** | 15 — calibration analysis |
| **Owner** | Khalil Dridi (D26) |
| **Reviewer** | Donia Mabrouk; independent D32 teach-back recorded 15 Dec |
| **Status** | Content reviewed; revised-head acceptance and merge pending |
| **Date** | 2026-12-13 |
| **Source** | Clean analysis commit `a3957bb`; full SHA in the evidence JSON |

## 1. In one paragraph

The analysis checked whether saved spoof probabilities matched the observed
frequency of spoofed clips on the accepted FoR test split. It compared the raw
model's sigmoid probability with the probability from its already frozen
calibration. Ten equal-width bins gave reliability diagrams and expected
calibration error (ECE). It also described deferral using the existing frozen
uncertain band. Nothing was retrained, fitted, selected or scored again.
External calibration and shift conclusions remain unavailable under D74.

## 2. Inputs → outputs

| | What | Path |
|---|---|---|
| In | Accepted v1 bundle-seed scores, CSV + JSON | Outside Git: Stage 11 `cnn-v1-seed0` |
| In | Accepted v2 bundle-seed scores, CSV + JSON | Outside Git: Stage 11 v2 `crnn-v2-seed1` |
| In | Acceptance reports | `docs/audit_evidence/stage11_run/metrics_report.json`, `stage11_v2_run/metrics_report.json` |
| In | Frozen FoR manifest and policies | `data/manifests/for2sec_frozen_manifest.csv`; policy paths in the report |
| Out | JSON, bins CSV, Markdown, PNG/SVG plots, checksums | [stage15_for](../audit_evidence/stage15_for/README.md) |
| Out | Reproduction guide and report draft | [guide](../stage15_calibration.md), [report](../report/stage15.md) |

## 3. How it works, step by step

1. Verify accepted report and score/sidecar SHA-256 identities.
2. Check the exact FoR test clip IDs, labels and speaker groups against F2.
3. Check the frozen calibration and stored verdicts without replacing stored p.
4. Convert raw logits to uncalibrated probability with a stable sigmoid.
5. Bin each before/after probability once in `[0,.1), ... [.9,1]`.
6. Calculate mean p, observed spoof frequency and count-weighted absolute gaps.
7. Describe deferral and forced-binary errors inside/outside the frozen band.
8. Export aggregate results from a clean checkout, with provenance and hashes.

## 4. Key decisions and why

- **D2:** calibration and risk policy were fitted on FoR val-B only; test analysis does not refit them.
- **D31, D41, D45:** reuse saved Stage 11 outputs and only the bundle seeds' frozen probabilities.
- **Protocol §10:** ten equal-width bins, ECE and reliability diagrams before/after calibration.
- **D74:** no accepted external result and no analysis of preserved external scores.
- **D32:** acceptance requires content review and an independent reviewer teach-back.

## 5. Evidence

[verified] Source: [calibration_report.json](../audit_evidence/stage15_for/calibration_report.json).
Each model used the same 2,658 test clips (1,338 FAKE / 1,320 REAL).

| Model | ECE before | ECE after | After − before | Deferred / all test clips |
|---|---:|---:|---:|---:|
| CNN v1 seed 0 | 0.11468263 | 0.00438326 | −0.11029937 | 273 / 2,658 (10.2709%) |
| CRNN v2 seed 1 | 0.00537390 | 0.00491716 | −0.00045674 | 275 / 2,658 (10.3461%) |

The point-estimate ECE was lower after the frozen calibration for both models on
this in-domain test set. The report does not test statistical significance or
claim that one model generalizes better. The JSON includes exact values and
inside/outside-band denominators. [Checksums](../audit_evidence/stage15_for/SHA256SUMS.txt)
bind all seven generated exports. Tests cover hand-calculated ECE, boundaries,
empty bins, invalid inputs, tampering, wrong runs, calibration drift and export.

## 6. Limitations

- H3 is **not established**; no external calibration or RQ4 shift comparison is available under D74.
- ECE is bin-dependent and descriptive. Small populated bins can have noisy observed frequencies.
- The ≤10% deferral target was fitted on val-B, not guaranteed on the test split.
- Baseline SVM scores are not probabilities; other seeds lack a frozen policy. Their ECE is N/A.
- This does not repeat Stage 11 inference or Stage 16 subgroup/speaker analysis.
- Content review and independent D32 teach-back are recorded below; revised-head acceptance and merge remain pending.

## 7. Questions the professor may ask

1. **What does ECE measure?** The count-weighted gap between predicted spoof probability and observed spoof frequency within ten bins.
2. **What is before versus after?** Sigmoid of the original logit versus saved frozen calibrated p; no fitting was done here.
3. **Which rows enter it?** Every accepted FoR test clip, including uncertain verdicts. There are 2,658 per model.
4. **What happens at p=1 or in an empty bin?** One belongs in the last bin; an empty bin has null means and zero weight.
5. **Why can test deferral exceed 10%?** The constraint applied to val-B at fit time; the frozen band can defer more on another split.
6. **Does lower FoR ECE establish H3?** No. H3 concerns external shift; D74 leaves it not established.
7. **Why omit baseline ECE?** Its uncalibrated SVM score is not P(spoof); inventing a conversion would introduce a new fitted rule.

Reviewer record: Donia Mabrouk, 2026-12-15 at 14:05 Tunis, orally and without
asking the author, on this brief at `f967e1ad6c4ec6528ee45128f037aef42f90ac3b`.
Donia stated that she independently answered all seven section 7 questions:
ECE definition; before/after; included rows; p=1 and empty bins; test deferral
above 10%; why FoR ECE does not establish H3; and why baseline ECE is unavailable.
Corrections to the brief: none. This records her reported teach-back, not a
verbatim transcript or newly authored answers. [Direct reviewer record](https://github.com/kahlanzzi/voice-spoofing-detection/pull/276#issuecomment-7735929365).
[Content review and requested revisions](https://github.com/kahlanzzi/voice-spoofing-detection/pull/276#pullrequestreview-6351592302).
Revised-head acceptance and merge remain pending.

## 8. How to verify or reproduce it

```powershell
python -m pip install -r requirements-stage15.txt
python -m pytest -q tests/evaluation/test_reliability.py tests/evaluation/test_stage15_report.py
python -m src.evaluation.stage15_report --v1-scores C:/evidence/v1/clip_scores --v2-scores C:/evidence/v2/clip_scores --out C:/evidence/stage15-new
```

Use a clean checkout and the hash-matching accepted score/sidecar pairs outside
Git. No GPU, audio or model is needed. See the [guide](../stage15_calibration.md)
for full checks, output format and the cross-platform floating-point tolerance.
