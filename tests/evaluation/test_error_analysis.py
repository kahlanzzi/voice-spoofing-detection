from types import SimpleNamespace

import numpy as np
import pytest

from src.evaluation.error_analysis import error_counts, score_diagnostics


def test_deferral_is_separate_from_wrong_verdicts():
    result = error_counts([0, 1, 0, 1], [1, 0, 0, 1], [1, 1, 0, 0])
    assert result["false_synthetic_forced"] == 1
    assert result["false_authentic_forced"] == 1
    assert result["forced_binary_error_rate"] == .5
    assert result["wrong_non_deferred"] == 0
    assert result["non_deferred_error_rate"] == 0
    assert result["n_deferred"] == 2


def test_empty_and_single_class_rates_are_null():
    empty = error_counts([], [], [])
    assert empty["n"] == 0 and empty["forced_binary_error_rate"] is None
    real = error_counts([0], [1], [1])
    assert real["forced_binary_fpr"] == 1
    assert real["forced_binary_fnr"] is None
    assert real["non_deferred_error_rate"] is None


@pytest.mark.parametrize("args", [([0], [], []), ([[0]], [0], [0]), ([2], [0], [0]), ([0], [2], [0]), ([0], [0], [2])])
def test_bad_counts_fail(args):
    with pytest.raises(ValueError):
        error_counts(*args)


def clips(p=(0, .6, 1)):
    return SimpleNamespace(label=("REAL", "FAKE", "FAKE"), raw_score=np.array([-2, 0, 2]),
                           p=np.array(p), prediction=("authentic", "uncertain", "synthetic"))


def test_bins_include_endpoints_and_keep_all_rows():
    result = score_diagnostics(clips(), .633, ["REAL", "FAKE_other", "FAKE_mp3"])
    bins = result["confidence"]["bins"]
    assert bins[6]["n"] == 1 and bins[9]["n"] == 2
    assert sum(b["n"] for b in bins) == 3
    assert result["subgroups"]["FAKE_other"]["false_authentic_forced"] == 1
    assert result["deferral"]["deferred"]["n"] == 1


def test_baseline_confidence_is_not_invented():
    scores = clips()
    scores.p = None
    scores.prediction = ("authentic", "authentic", "synthetic")
    result = score_diagnostics(scores, .1, ["REAL", "FAKE_other", "FAKE_mp3"])
    assert result["confidence"]["status"] == "not applicable"
    assert result["overall"]["n_deferred"] == 0


@pytest.mark.parametrize("groups", [["REAL"], ["REAL", "wrong", "FAKE_mp3"], ["FAKE_mp3", "FAKE_other", "REAL"]])
def test_bad_subgroup_join_fails(groups):
    with pytest.raises(ValueError):
        score_diagnostics(clips(), .5, groups)


def test_unknown_label_is_not_silently_treated_as_real():
    scores = clips()
    scores.label = ("unknown", "FAKE", "FAKE")
    with pytest.raises(ValueError, match="REAL or FAKE"):
        score_diagnostics(scores, .5, ["REAL", "FAKE_other", "FAKE_mp3"])
