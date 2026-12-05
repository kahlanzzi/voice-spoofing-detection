# Stage 14 v1 — FoR test robustness results

**Status:** observed output from the once-only official run; Donia's independent
results review and approval were reported by Malak as completed in person on
2026-12-05. D32 teach-back and stage closure remain pending.
**Code commit:** `579a79eb737021b1c89ca2c7156c541ecdb786ea`.
The frozen baseline and F4 CNN bundle seed were scored as separate model sets on
the nine predeclared conditions. Each model's report records 2,658 test rows:
1,320 REAL and 1,338 FAKE. Stage 11 clean scores were reused.

## H6: 3.4 kHz bandwidth limit

The preregistered H6 measure is the **forced-binary REAL false-synthetic rate at the
frozen F4 threshold**, not the three-way synthetic rate. For `cnn-v1-seed0`, the
clean rate was `0.0022727272727272726` and the degraded rate was
`0.0015151515151515152`. The reported difference (degraded minus clean) was
`-0.0007575757575757575`, with a 95% bootstrap interval
`[-0.003695834183186719, 0.0015384615384615387]` from 2,000 resamples.
The generated report records `h6_supported: false`. This is the observed result
for the frozen model and test set; it is not a change to
the hypothesis or a claim about other datasets.

The descriptive three-way REAL rates were synthetic `0.0` clean and degraded,
and uncertain `0.004545454545454545` clean versus `0.005303030303030303`
degraded. The CNN EER changed from `0.0007575757575757576` to
`0.020179372197309364` under this condition; the baseline EER changed from
`0.001494768310911776` to `0.42152466367713004`. These EER values describe
robustness; they do not replace H6's primary measure.

The exact nine-condition metrics, uncertainty intervals, hashes and provenance
are in [`../audit_evidence/stage14_v1/`](../audit_evidence/stage14_v1/).
Per-clip condition scores remain on Drive. No threshold, policy, model or
preprocessing setting was fitted or changed after seeing FoR test results.
