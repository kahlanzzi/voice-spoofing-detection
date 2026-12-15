# Stage 15: offline FoR calibration reporting

This command reads accepted Stage 11 score files, never audio or models.
It produces ten-bin reliability diagrams, ECE before/after frozen calibration,
and descriptive deferral statistics. D74 excludes all external score analysis.
It needs neither a GPU nor a new Colab session.

Install the small reporting dependency set in a Python 3.13 environment:

```powershell
python -m pip install -r requirements-stage15.txt
python -m src.evaluation.stage15_report --v1-scores C:/evidence/v1/clip_scores --v2-scores C:/evidence/v2/clip_scores --out C:/evidence/stage15-new
```

The input folders need only `cnn-v1-seed0.csv/.json` and `crnn-v2-seed1.csv/.json`,
respectively. Obtain them from the accepted shared Drive Stage 11 output folders.
Keep them outside the repository. The output must be a new folder outside the
repository; existing output is never overwritten. Use a clean committed checkout.

The command binds inputs to the accepted metrics report digests in
`src/evaluation/stage15_report.py`, rather than accepting arbitrary test scores.
It checks file hashes, sidecar/run identity, all accepted Stage 11 checks, exact
frozen FoR test membership/labels/groups, policy hash, stored probabilities and
stored three-way verdicts. A mismatch stops reporting. Model and data pins are
unchanged. The accepted file hashes are authoritative; the supplemental numeric
calibration check allows eight float64 epsilons of absolute platform drift and
records the maximum observed difference. Calculations use the saved p unchanged.

Positive is FAKE/spoof. Before calibration means `sigmoid(raw BCE logit)`;
after means saved calibrated p. Ten equal-width bins are `[0,.1), ... [.9,1]`.
ECE is the sum of bin-frequency weights times the absolute difference between
mean p and observed spoof frequency, over every test clip. Empty-bin means are
null and their contribution is zero. No seed selection or fitting occurs.

The JSON preserves full precision, input hashes, analysis commit and runtime.
CSV has the 40 aggregate bin rows (two models, two views, ten bins).
PNG/SVG figures show reliability and bin counts. Markdown gives a compact
summary. `SHA256SUMS.txt` covers those seven exports; text uses LF on Windows too.
Compare numeric output when reproducing on another platform; figure bytes can
depend on the plotting environment.

The frozen uncertain band is unchanged. Deferral uses stored server labels.
Inside/outside-band error rates are descriptive forced-binary errors at the
frozen threshold, with explicit denominators and null for an empty subset.
The test-minus-val-B deferral difference describes an in-domain split comparison;
it is not an external-shift result. Baseline SVM and nonbundle seeds have no
applicable frozen probability calibration, so ECE is N/A for them.

Run the tests with `python -m pytest -q tests/evaluation/test_reliability.py
tests/evaluation/test_stage15_report.py`. Plotting tests explicitly skip if the
optional Matplotlib package is absent; install the reporting requirements to run
them. Hash/count tests also validate committed aggregate evidence without loading
any per-clip score file.

The FoR governance guard has three exact-line exceptions for this reader's
accepted-report split validation, F2 manifest metadata filter and output split
label. It does not exempt the module as a whole. A regression test confirms that
adding a test-split scoring call is still rejected; these explicit exceptions
are part of this PR's human review.

Acceptance requires Donia's content review and a named independent reviewer
answering the brief's questions without the author, with corrections recorded (D32).
