import json

import numpy as np
import pytest

from src.evaluation.reliability import BIN_EDGES, reliability, sigmoid_logits


def test_hand_calculated_weighted_ece():
    # First bin: n=2, mean=.05, frequency=.5, gap=.45. Last: n=1, gap=.1.
    result = reliability([0, 1, 1], [0, .1 - .0, .9])
    # .1 belongs in bin 1, not bin 0.
    assert result["bins"][0]["count"] == 1
    assert result["bins"][1]["count"] == 1
    result = reliability([0, 1, 1], [.02, .08, .9])
    assert result["ece"] == pytest.approx(.45 * 2 / 3 + .1 / 3)
    assert sum(b["count"] for b in result["bins"]) == 3
    assert result["bins"][0]["n_spoof"] == 1


def test_all_edges_and_endpoints_are_included_once():
    result = reliability(np.zeros(11), BIN_EDGES)
    assert [b["count"] for b in result["bins"]] == [1] * 9 + [2]
    assert result["n"] == 11
    assert result["bins"][-1]["upper_inclusive"]
    assert result["ece"] == pytest.approx(.5)


def test_empty_bins_are_null_not_nan():
    result = reliability([0, 1], [0, 1])
    assert result["ece"] == 0
    assert result["bins"][3]["mean_p"] is None
    assert result["bins"][3]["spoof_frequency"] is None
    assert result["bins"][3]["ece_contribution"] == 0
    json.dumps(result, allow_nan=False)


@pytest.mark.parametrize("y,p", [([], []), ([0], [0, 1]), ([[0]], [0]),
    ([0], [[0]]), ([2], [.5]), ([0], [float("nan")]), ([1], [float("inf")]),
    ([0], [-.1]), ([0], [1.01])])
def test_invalid_inputs_fail(y, p):
    with pytest.raises(ValueError):
        reliability(y, p)


def test_sigmoid_is_stable_and_does_not_fit():
    with np.errstate(over="raise"):
        p = sigmoid_logits([-1000, 0, 1000])
    assert p.tolist() == [0, .5, 1]


@pytest.mark.parametrize("logits", [[], [[0]], [float("nan")]])
def test_bad_logits_fail(logits):
    with pytest.raises(ValueError):
        sigmoid_logits(logits)
