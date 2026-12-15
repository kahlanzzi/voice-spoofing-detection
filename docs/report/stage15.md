# Stage 15 — Calibration on accepted FoR outputs

Reviewed by Donia on 15 Dec; independent D32 teach-back recorded in the brief. Revised-head acceptance and merge pending.

Calibration was examined on the accepted internal FoR test outputs for the
frozen deployment seeds, CNN v1 seed 0 and CRNN v2 seed 1. Each set contained
the same 2,658 clips: 1,338 spoofed and 1,320 bona fide. Inputs were bound to
the accepted Stage 11 report hashes and the frozen manifest and risk policies.
No model inference, calibration fitting or threshold adjustment was performed.

For each model, sigmoid-transformed raw logits represented the probability
before calibration, and the saved calibrated probabilities represented after.
Reliability diagrams used ten equal-width bins `[0,.1), ... [.9,1]`, with spoof
as the positive class. ECE summed the absolute gap between each populated bin's
mean probability and observed spoof frequency, weighted by its clip count.
All clips, including deferred clips, entered the denominator.

| Model | ECE before | ECE after | Deferred / test clips |
|---|---:|---:|---:|
| CNN v1 seed 0 | 0.11468263 | 0.00438326 | 273 / 2,658 (10.2709%) |
| CRNN v2 seed 1 | 0.00537390 | 0.00491716 | 275 / 2,658 (10.3461%) |

Source for all counts and numerical values:
[aggregate JSON](../audit_evidence/stage15_for/calibration_report.json).
The [v1](../audit_evidence/stage15_for/reliability_v1.svg) and
[v2](../audit_evidence/stage15_for/reliability_v2.svg) diagrams include bin counts;
the [CSV](../audit_evidence/stage15_for/reliability_bins.csv) preserves all bin
statistics. ECE decreased after the frozen calibration for both models on this
in-domain set. These are descriptive point estimates, without a significance
claim or a model-selection conclusion. For v2, the change (about -0.00046) is
negligible: v2 was already well calibrated on this FoR test set before the
frozen calibration was applied.

The uncertain band remained the one fitted on val-B. Its ≤10% target applied
to the fit split and did not guarantee a ≤10% test deferral rate. The JSON
also reports forced-binary errors inside and outside that band, with explicit
denominators. This describes the in-domain split comparison, not external shift.

The SVM baseline and nonbundle seeds had no applicable frozen probability
calibration, so no ECE was invented for them. D74 prohibited analysis of the
invalid external run's scores. Consequently, **H3 was not established**, and the
external deferral-under-shift comparison for RQ4 was unavailable. No external
score, audio or incident artifact was accessed for this analysis.

The [brief](../stages/stage15-calibration.md) gives the remaining review gate and
limitations; the [guide](../stage15_calibration.md) gives reproduction steps.
