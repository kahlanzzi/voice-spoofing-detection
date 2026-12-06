"""Window labels and the file decision from calibrated window probabilities (D63, ADR 0016; D34).

The caller calibrates each D17-kept window once (policy.calibration.transform on its raw logit) and
passes the resulting p values here. Nothing here calibrates: p is already calibrated, so calling
RiskPolicy.decide() on it would calibrate a second time (ADR 0016).

- label_windows(): one label per window. A dropped window (p is None) is "no_speech"; a kept window
  gets the three_way_decisions label of its own p.
- uncertain_band(): the band's bounds [threshold - half_width, threshold + half_width], computed as
  three_way_decisions computes them and not clamped to [0, 1]; shared by uploads and live (api/).
- file_decision(): spoof_probability is the unrounded float64 mean of the kept p values (the D34 mean,
  the same np.mean as Stage 13); the verdict is three_way_decisions on that exact mean; confidence is
  max(p, 1 - p) of the same mean rounded to two decimals (FR-06); risk level from RISK_LEVELS (FR-07).
  One or two kept windows are a normal result (D63); zero kept windows are the caller's no_speech case.
"""
from __future__ import annotations

import math
from collections.abc import Sequence
from dataclasses import dataclass
from numbers import Real

import numpy as np

from src.risk.decisions import three_way_decisions
from src.risk.policy import RISK_LEVELS

NO_SPEECH = "no_speech"


@dataclass(frozen=True)
class FileDecision:
    spoof_probability: float  # unrounded
    prediction: str
    confidence: float  # rounded to 2 decimals
    risk_level: str


def _probability(value) -> float:
    if isinstance(value, bool) or not isinstance(value, Real) or not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError(f"a calibrated probability must be a number in [0, 1], got {value!r}")
    return float(value)


def uncertain_band(threshold: float, half_width: float) -> tuple[float, float]:
    """(lower, upper) = (threshold - half_width, threshold + half_width), the three_way_decisions bounds."""
    return (threshold - half_width, threshold + half_width)


def label_windows(p_values: Sequence[float | None], policy) -> list[str]:
    """Labels in window order: "no_speech" for None, else three_way_decisions on that window's p."""
    labels = [NO_SPEECH] * len(p_values)
    kept = [(i, _probability(p)) for i, p in enumerate(p_values) if p is not None]
    if kept:
        p = np.asarray([value for _, value in kept], dtype=np.float64)
        for (i, _), label in zip(kept, three_way_decisions(p, policy.threshold, policy.half_width)):
            labels[i] = str(label)
    return labels


def file_decision(kept_p: Sequence[float], policy) -> FileDecision:
    """The file result from the kept windows' p values; ValueError if there are none."""
    values = np.asarray([_probability(p) for p in kept_p], dtype=np.float64)
    if values.size == 0:
        raise ValueError("no kept window: the file has no decision (no_speech)")
    mean = float(np.mean(values, dtype=np.float64))
    (prediction,) = three_way_decisions(np.asarray([mean]), policy.threshold, policy.half_width)
    prediction = str(prediction)
    return FileDecision(spoof_probability=mean, prediction=prediction,
                        confidence=round(max(mean, 1.0 - mean), 2), risk_level=RISK_LEVELS[prediction])
