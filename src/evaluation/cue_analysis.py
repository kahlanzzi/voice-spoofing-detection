"""Pre-registered H7/D43 statistics on paired saved scores and frozen F3 cues."""
from __future__ import annotations
from dataclasses import asdict
import numpy as np
from src.evaluation.bootstrap import bootstrap_ci


def finite_vector(values):
    data = np.asarray(values, dtype=np.float64)
    if data.ndim != 1 or not len(data) or not np.isfinite(data).all():
        raise ValueError("requires a nonempty finite vector")
    return data


def average_ranks(values):
    """Average ranks for ties, matching Spearman's rank definition."""
    data = finite_vector(values)
    order = np.argsort(data, kind="stable")
    ordered = data[order]
    starts = np.r_[0, np.flatnonzero(np.diff(ordered) != 0) + 1]
    ends = np.r_[starts[1:], len(data)]
    ranked = np.empty(len(data), dtype=np.float64)
    ranked[order] = np.repeat((starts + ends - 1) / 2 + 1, ends - starts)
    return ranked


def spearman(x, y):
    x, y = average_ranks(x), average_ranks(y)
    if len(x) != len(y):
        raise ValueError("paired ranks differ in length")
    x, y = x - x.mean(), y - y.mean()
    denominator = float(np.sqrt(np.dot(x, x) * np.dot(y, y)))
    if denominator == 0:
        raise ValueError("constant ranks: correlation undefined")
    return float(np.clip(np.dot(x, y) / denominator, -1., 1.))


def correlation(x, y, groups, *, n_resamples=2000, seed=2026):
    """D14 cluster bootstrap; retain undefined estimates and invalid draw counts."""
    x, y = finite_vector(x), finite_vector(y)
    if len(x) != len(y) or len(groups) != len(x):
        raise ValueError("correlation inputs are not paired")
    try:
        estimate = spearman(x, y)
    except ValueError as exc:
        return {"status": "undefined", "reason": str(exc), "estimate": None,
                "ci": None, "n": len(x), "n_groups": len(set(groups)),
                "bootstrap_not_run": True}
    try:
        interval = asdict(bootstrap_ci(lambda i: spearman(x[i], y[i]), len(x),
                           clusters=groups, n_resamples=n_resamples, seed=seed))
    except ValueError as exc:
        # The full-data statistic passed above: this is the all-invalid-bootstrap case.
        return {"status": "interval_unavailable", "reason": str(exc), "estimate": estimate,
                "ci": None, "n": len(x), "n_groups": len(set(groups)),
                "n_invalid": n_resamples, "n_resamples": n_resamples}
    return {"status": "computed", "estimate": estimate, "ci": interval,
            "association": interval["low"] > 0 or interval["high"] < 0,
            "n": len(x), "n_groups": len(set(groups))}


def quartile_table(train, test, score, predicted):
    """Linear train quartiles; ties go to lower bin; empty bins stay explicit."""
    train, test, score = map(finite_vector, (train, test, score))
    predicted = np.asarray(predicted)
    if len(test) != len(score) or predicted.shape != test.shape or predicted.dtype != bool:
        raise ValueError("quartile inputs are not paired binary predictions")
    cuts = np.quantile(train, [.25, .5, .75], method="linear")
    bins = np.searchsorted(cuts, test, side="left")
    rows = []
    for q in range(4):
        use = bins == q
        n = int(use.sum())
        rows.append({"quartile": q + 1, "n": n,
                     "median_score": float(np.median(score[use])) if n else None,
                     "forced_fake_rate": float(predicted[use].mean()) if n else None})
    return {"train_n": len(train), "boundaries": cuts.tolist(),
            "ties": "value equal to a boundary enters the lower quartile; empty bins retained",
            "duplicate_boundaries": len(set(cuts)) != 3, "test_n": len(test), "rows": rows}


def silence_comparison(train_real, test_real, predicted, groups, *, n_resamples=2000, seed=2026):
    """H7 top minus bottom REAL false-synthetic rate, boundaries from train only."""
    train, test = finite_vector(train_real), finite_vector(test_real)
    pred = np.asarray(predicted)
    if pred.shape != test.shape or pred.dtype != bool or len(groups) != len(test):
        raise ValueError("H7 inputs must be paired binary predictions and groups")
    if min(train.min(), test.min()) < 0 or max(train.max(), test.max()) > 1:
        raise ValueError("silence fractions must be in [0,1]")
    lower, upper = np.quantile(train, [.25, .75], method="linear")
    result = {"train_real_n": len(train), "test_real_n": len(test),
              "q25": float(lower), "q75": float(upper),
              "ties": "bottom <= q25; top >= q75; overlapping cutoffs are not estimable"}
    bottom, top = test <= lower, test >= upper
    for name, use in (("bottom", bottom), ("top", top)):
        result[name] = {"n": int(use.sum()), "false_synthetic": int(pred[use].sum()),
                        "rate": float(pred[use].mean()) if use.any() else None}
    if lower >= upper or not top.any() or not bottom.any():
        return result | {"status": "not_estimable", "outcome": "not established",
                         "reason": "overlapping train cutoffs or empty test tail", "ci": None}
    def difference(indices):
        hi, lo = top[indices], bottom[indices]
        if not hi.any() or not lo.any():
            raise ValueError("resample lacks a silence tail")
        return float(pred[indices][hi].mean() - pred[indices][lo].mean())
    estimate = difference(np.arange(len(test)))
    try:
        interval = asdict(bootstrap_ci(difference, len(test), clusters=groups,
                                       n_resamples=n_resamples, seed=seed))
    except ValueError as exc:
        return result | {"status": "interval_unavailable", "estimate": estimate,
                         "outcome": "not established", "ci": None, "reason": str(exc),
                         "n_resamples": n_resamples, "n_invalid": n_resamples}
    supported = estimate >= .05 and interval["low"] > 0
    return result | {"status": "computed", "estimate": estimate, "ci": interval,
                     "outcome": "supported" if supported else "not supported"}
