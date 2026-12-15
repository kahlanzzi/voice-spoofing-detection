"""Synthetic statistical fixtures; no data or model access."""
import numpy as np
import pytest
from src.evaluation.cue_analysis import average_ranks, spearman, correlation, quartile_table, silence_comparison


def test_average_tied_ranks_and_monotone_rho():
    assert average_ranks([2,1,2,4]).tolist() == [2.5,1,2.5,4]
    assert spearman([2,1,2,4], [4,2,4,8]) == pytest.approx(1)
    assert spearman([1,2,3], [3,2,1]) == pytest.approx(-1)
    with pytest.raises(ValueError, match='constant'):
        spearman([1,1,1],[1,2,3])


def test_correlation_deterministic_cluster_ci():
    a=correlation([1,2,3,4], [1,4,2,3], ['a','a','b','b'],n_resamples=80)
    b=correlation([1,2,3,4], [1,4,2,3], ['a','a','b','b'],n_resamples=80)
    assert a == b and a['ci']['n_resamples'] == 80
    assert correlation([1,1],[1,2],['a','b'])['status'] == 'undefined'


def test_quartiles_use_train_only_with_ties_and_empty_bins():
    a=quartile_table([1,1,1,1], [0,1,2], [3,4,5], np.array([False,True,True]))
    assert a['boundaries'] == [1,1,1]
    assert [r['n'] for r in a['rows']] == [2,0,0,1]
    assert a['rows'][1]['median_score'] is None
    b=quartile_table([1,1,1,1], [100,200], [3,4], np.array([True,True]))
    assert a['boundaries'] == b['boundaries']


def test_h7_threshold_ci_and_tail_counts():
    r=silence_comparison(np.arange(100)/100, np.arange(100)/100,
       np.arange(100)>=75, [str(i//2) for i in range(100)],n_resamples=100)
    assert r['outcome'] == 'supported'
    assert r['bottom']['rate'] == 0 and r['top']['rate'] == 1
    assert r['estimate'] == 1 and r['ci']['low'] == 1


def test_h7_zero_errors_does_not_mean_no_shortcuts():
    r=silence_comparison([0,.2,.8,1],[0,.1,.9,1],np.zeros(4,dtype=bool),list('abcd'),n_resamples=100)
    assert r['outcome'] == 'not supported' and r['ci']['high'] == 0
    assert r['ci']['n_invalid'] > 0


def test_h7_constant_train_is_not_estimable():
    r=silence_comparison([0,0,0],[0,.1],np.zeros(2,dtype=bool),list('ab'),n_resamples=10)
    assert r['outcome'] == 'not established' and r['ci'] is None


@pytest.mark.parametrize('bad',[[np.nan],[np.inf],[],[[1]]])
def test_invalid_vectors_fail(bad):
    with pytest.raises(ValueError):
        spearman(bad,bad)


def test_correlation_counts_constant_cluster_resamples():
    r=correlation([1,1,2,2],[1,1,2,2],['a','a','b','b'],n_resamples=100)
    assert r['estimate'] == pytest.approx(1)
    assert 0 < r['ci']['n_invalid'] < 100


def test_mismatched_pairs_and_nonbinary_predictions_are_refused():
    with pytest.raises(ValueError,match='paired'):
        correlation([1,2],[1,2,3],list('ab'))
    with pytest.raises(ValueError,match='binary'):
        silence_comparison([0,1],[0,1],[0,1],list('ab'))
    with pytest.raises(ValueError,match='binary'):
        quartile_table([0,1],[0,1],[0,1],np.array([0,1]))
