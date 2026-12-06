"""Tests for src/risk/aggregate.py: window labels and the D34 file mean on calibrated p (D63, ADR 0016)."""
from __future__ import annotations

import numpy as np
import pytest

from src.risk.aggregate import NO_SPEECH, FileDecision, file_decision, label_windows, uncertain_band
from src.risk.calibration import PlattCalibration
from src.risk.decisions import three_way_decisions
from src.risk.policy import RiskPolicy


def _policy(threshold: float = 0.5, half_width: float = 0.1) -> RiskPolicy:
    return RiskPolicy(version="test-v1", calibration=PlattCalibration(a=1.0, b=0.0, n_spoof=10, n_bonafide=12),
                      threshold=threshold, half_width=half_width, target_deferral=0.10, n_spoof_fit=10,
                      n_bonafide_fit=12, deferral_on_fit=0.0909090909090909)


@pytest.fixture
def policy():
    return _policy()


@pytest.fixture
def no_recalibration(monkeypatch):
    """Fail the test if anything calibrates again or calls decide() on an already calibrated p."""
    calls = {"transform": 0, "decide": 0}

    def transform(self, scores):
        calls["transform"] += 1
        raise AssertionError("calibration called on an already calibrated p")

    def decide(self, scores):
        calls["decide"] += 1
        raise AssertionError("RiskPolicy.decide() called on an already calibrated p")

    monkeypatch.setattr(PlattCalibration, "transform", transform)
    monkeypatch.setattr(RiskPolicy, "decide", decide)
    return calls


def test_mean_is_unrounded_float64_bit_for_bit(policy):
    kept = [0.1, 0.2, 0.35]
    result = file_decision(kept, policy)
    expected = float(np.mean(np.asarray(kept, dtype=np.float64), dtype=np.float64))
    assert result.spoof_probability == expected
    assert result.spoof_probability.hex() == expected.hex()
    assert result.spoof_probability != round(expected, 2)
    assert result.confidence == round(max(expected, 1.0 - expected), 2) == 0.78


def test_one_and_two_kept_windows_give_a_normal_result(policy):
    assert file_decision([0.9], policy) == FileDecision(0.9, "synthetic", 0.9, "HIGH")
    two = file_decision([0.05, 0.25], policy)
    assert two.spoof_probability == float(np.mean([0.05, 0.25], dtype=np.float64))
    assert (two.prediction, two.risk_level) == ("authentic", "LOW")


def test_zero_kept_windows_has_no_decision(policy):
    with pytest.raises(ValueError, match="no_speech"):
        file_decision([], policy)


def test_three_way_bounds_on_windows(policy):
    lower = policy.threshold - policy.half_width
    upper = policy.threshold + policy.half_width
    p = [np.nextafter(lower, 0.0), lower, np.nextafter(upper, 0.0), upper, 1.0, 0.0]
    assert label_windows([float(v) for v in p], policy) == [
        "authentic", "uncertain", "uncertain", "synthetic", "synthetic", "authentic"]


@pytest.mark.parametrize("offset, expected", [(-1, "authentic"), (0, "uncertain")])
def test_three_way_lower_bound_on_the_file_mean(policy, offset, expected):
    lower = policy.threshold - policy.half_width
    value = float(np.nextafter(lower, 0.0)) if offset else lower
    assert file_decision([value], policy).prediction == expected


def test_file_mean_exactly_on_the_upper_bound_is_synthetic():
    policy = _policy(threshold=0.5, half_width=0.25)  # bounds 0.25 and 0.75 are exact in binary64
    result = file_decision([0.5, 1.0], policy)  # mean exactly 0.75
    assert result.spoof_probability == 0.75
    assert (result.prediction, result.risk_level) == ("synthetic", "HIGH")


def test_dropped_windows_are_no_speech_and_keep_their_place(policy):
    assert label_windows([None, 0.9, None, 0.1, 0.5], policy) == [
        NO_SPEECH, "synthetic", NO_SPEECH, "authentic", "uncertain"]
    assert label_windows([None, None], policy) == [NO_SPEECH, NO_SPEECH]
    assert label_windows([], policy) == []


def test_window_labels_and_file_verdict_use_the_same_rule(policy):
    for p in [0.0, 0.3999, 0.4, 0.5, 0.6, 0.61, 1.0]:
        assert label_windows([p], policy) == [file_decision([p], policy).prediction]


def test_neither_function_calibrates_or_calls_decide(policy, no_recalibration):
    label_windows([None, 0.2, 0.7], policy)
    file_decision([0.2, 0.7], policy)
    assert no_recalibration == {"transform": 0, "decide": 0}


@pytest.mark.parametrize("bad", [-0.01, 1.01, float("nan"), float("inf"), True, "0.5"])
def test_invalid_probabilities_raise(policy, bad):
    with pytest.raises(ValueError, match="calibrated probability"):
        file_decision([0.5, bad], policy)
    with pytest.raises(ValueError, match="calibrated probability"):
        label_windows([None, bad], policy)


@pytest.mark.parametrize("threshold, half_width", [(0.5, 0.1), (0.633, 0.364), (0.9, 0.3), (0.5691620221947037, 0.4288160673715899)])
def test_uncertain_band_is_the_three_way_bounds_unclamped(threshold, half_width):
    lower, upper = uncertain_band(threshold, half_width)
    assert (lower, upper) == (threshold - half_width, threshold + half_width)
    p = np.array([np.nextafter(lower, -1.0), lower, np.nextafter(upper, -1.0), upper])
    assert list(three_way_decisions(p, threshold, half_width)) == ["authentic", "uncertain", "uncertain", "synthetic"]
