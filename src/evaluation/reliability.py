"""Binary spoof-probability reliability, Protocol section 10 (Stage 15).

Ten equal-width bins: [0,.1), ... [.9,1]. ECE uses every supplied row,
weighted by bin count. Empty bins have null means and zero contribution.
This is calibration of P(spoof), not top-label confidence/accuracy.
"""
from __future__ import annotations

import math

import numpy as np

BIN_EDGES = np.array([index / 10 for index in range(11)], dtype=np.float64)


def reliability(labels, probabilities) -> dict:
    """Return strict-JSON-ready counts, spoof frequency, mean p and ECE."""
    y = np.asarray(labels)
    p = np.asarray(probabilities, dtype=np.float64)
    if y.ndim != 1 or p.ndim != 1 or len(y) != len(p) or len(y) == 0:
        raise ValueError("labels and probabilities must be nonempty paired 1-D arrays")
    if not np.isin(y, [0, 1]).all():
        raise ValueError("labels must be 0 (REAL) or 1 (FAKE)")
    if not np.isfinite(p).all() or (p < 0).any() or (p > 1).any():
        raise ValueError("probabilities must be finite and in [0,1]")
    # searchsorted respects the actual decimal bin edges (including p=.3).
    assigned = np.minimum(np.searchsorted(BIN_EDGES, p, side="right") - 1, 9)
    bins = []
    for index in range(10):
        selected = assigned == index
        count = int(selected.sum())
        positives = int(y[selected].sum())
        mean = float(p[selected].mean()) if count else None
        frequency = positives / count if count else None
        gap = abs(mean - frequency) if count else None
        bins.append({"index": index, "lower": float(BIN_EDGES[index]),
                     "upper": float(BIN_EDGES[index + 1]), "upper_inclusive": index == 9,
                     "count": count, "n_spoof": positives, "mean_p": mean,
                     "spoof_frequency": frequency, "absolute_gap": gap,
                     "ece_contribution": count / len(y) * gap if count else 0.0})
    return {"n": len(y), "n_spoof": int(y.sum()), "n_bonafide": int(len(y) - y.sum()),
            "ece": math.fsum(row["ece_contribution"] for row in bins), "bins": bins}


def sigmoid_logits(logits) -> np.ndarray:
    """Uncalibrated BCE model probability; stable even at extreme logits."""
    scores = np.asarray(logits, dtype=np.float64)
    if scores.ndim != 1 or scores.size == 0 or not np.isfinite(scores).all():
        raise ValueError("logits must be a nonempty finite 1-D array")
    result = np.empty_like(scores)
    positive = scores >= 0
    result[positive] = 1 / (1 + np.exp(-scores[positive]))
    exp = np.exp(scores[~positive])
    result[~positive] = exp / (1 + exp)
    return result
