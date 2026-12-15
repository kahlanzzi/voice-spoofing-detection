# Stage 15 — FoR test calibration

Descriptive, pending review. No external result; H3 not established.

| Model | N | ECE before | ECE after | After − before | Deferral |
|---|---:|---:|---:|---:|---:|
| v1 | 2658 | 0.11468263 | 0.00438326 | -0.11029937 | 0.10270880 |
| v2 | 2658 | 0.00537390 | 0.00491716 | -0.00045674 | 0.10346125 |

Bins: [0,.1), … [.9,1]. Empty-bin means are null; all test rows enter ECE.
Before = sigmoid(raw logit); after = frozen calibrated p. No refitting, retuning or inference.
Baseline and other seeds have no applicable frozen probability calibration.
H3 and the external RQ4 comparison are unavailable under D74.
Review the JSON for exact counts, hashes, frozen-band denominators and runtime provenance.
