"""Descriptive error counts from saved FoR scores, without fitting or inference."""
from __future__ import annotations

import numpy as np

from src.evaluation.reliability import BIN_EDGES

SUBGROUPS = ("REAL", "FAKE_mp3", "FAKE_other")


def error_counts(labels, predicted_spoof, deferred) -> dict:
    """Separate forced-binary errors, wrong non-deferred verdicts and deferrals.

    Empty slices are retained with zero counts and null rates. Uncertainty is
    neither counted as a wrong verdict nor excluded from forced-binary counts.
    """
    y = np.asarray(labels)
    predicted = np.asarray(predicted_spoof)
    abstain = np.asarray(deferred)
    if any(a.ndim != 1 for a in (y, predicted, abstain)) or not len(y) == len(predicted) == len(abstain):
        raise ValueError("error inputs must be paired 1-D arrays")
    if not np.isin(y, [0, 1]).all() or not np.isin(predicted, [False, True]).all() or not np.isin(abstain, [False, True]).all():
        raise ValueError("labels and decision masks must be binary")
    predicted, abstain = predicted.astype(bool), abstain.astype(bool)
    spoof = y == 1
    wrong = predicted != spoof
    n = len(y)
    n_spoof = int(spoof.sum())
    n_real = n - n_spoof
    fp = int((predicted & ~spoof).sum())
    fn = int((~predicted & spoof).sum())
    n_deferred = int(abstain.sum())
    n_decided = n - n_deferred
    wrong_decided = int((wrong & ~abstain).sum())
    return {"n": n, "n_spoof": n_spoof, "n_bonafide": n_real,
            "false_synthetic_forced": fp, "false_authentic_forced": fn,
            "forced_binary_error_rate": (fp + fn) / n if n else None,
            "forced_binary_fpr": fp / n_real if n_real else None,
            "forced_binary_fnr": fn / n_spoof if n_spoof else None,
            "forced_binary_recall": (n_spoof - fn) / n_spoof if n_spoof else None,
            "n_deferred": n_deferred, "deferral_rate": n_deferred / n if n else None,
            "deferred_bonafide": int((abstain & ~spoof).sum()),
            "deferred_spoof": int((abstain & spoof).sum()),
            "n_non_deferred": n_decided, "wrong_non_deferred": wrong_decided,
            "non_deferred_error_rate": wrong_decided / n_decided if n_decided else None}


def score_diagnostics(scores, threshold: float, subgroups) -> dict:
    """Group verified saved scores by subgroup, displayed confidence and deferral.

    Caller supplies the frozen threshold, verified score file and F2 subgroup
    join. Baseline margins have no confidence or uncertain-band interpretation.
    """
    if not np.isin(scores.label, ["REAL", "FAKE"]).all():
        raise ValueError("saved labels must be REAL or FAKE")
    labels = np.array([1 if value == "FAKE" else 0 for value in scores.label])
    groups = np.asarray(subgroups)
    if groups.ndim != 1 or len(groups) != len(labels) or not np.isin(groups, SUBGROUPS).all():
        raise ValueError("subgroups must match the saved rows and frozen FoR subgroup names")
    expected_labels = np.where(groups == "REAL", "REAL", "FAKE")
    if not np.array_equal(expected_labels, scores.label):
        raise ValueError("subgroup classes differ from saved labels")
    if not np.isfinite(threshold):
        raise ValueError("frozen threshold must be finite")
    decision_score = scores.raw_score if scores.p is None else scores.p
    predicted = decision_score >= threshold
    deferred = np.array(scores.prediction) == "uncertain"

    def summarize(mask):
        return error_counts(labels[mask], predicted[mask], deferred[mask])

    output = {"overall": summarize(np.ones(len(labels), dtype=bool)),
              "subgroups": {name: summarize(groups == name) for name in SUBGROUPS},
              "deferral": {"deferred": summarize(deferred), "non_deferred": summarize(~deferred)},
              "threshold": float(threshold), "threshold_scale": "raw_score" if scores.p is None else "calibrated_p"}
    if scores.p is None:
        output["confidence"] = {"status": "not applicable", "reason": "baseline SVM margin is not a probability"}
    else:
        # FR-06 displayed confidence uses Python round, not np.round. It is
        # used for this descriptive binning only, never to reconstruct verdicts.
        confidence = np.array([round(max(float(p), 1 - float(p)), 2) for p in scores.p])
        assigned = np.minimum(np.searchsorted(BIN_EDGES, confidence, side="right") - 1, 9)
        output["confidence"] = {"definition": "FR-06: round(max(p, 1-p), 2)", "bins": [
            {"index": i, "lower": float(BIN_EDGES[i]), "upper": float(BIN_EDGES[i + 1]),
             "upper_inclusive": i == 9, **summarize(assigned == i)} for i in range(10)]}
    return output
