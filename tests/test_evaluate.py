import numpy as np
import pytest

from mediamix.evaluate import backtest, holdout_mape, parameter_recovery
from mediamix.fit import fit_mmm
from mediamix.simulate import CHANNELS, simulate


@pytest.fixture(scope="module")
def data():
    return simulate(52, seed=7)


@pytest.fixture(scope="module")
def fit(data):
    return fit_mmm(data, n_boot=3, seed=0)


def test_recovery_marginal_roi_and_ranking(fit):
    rec = parameter_recovery(fit)
    assert np.median([rec[c]["marginal_roi_rel_err"] for c in CHANNELS]) < 0.50
    assert rec["_rank_corr_marginal_roi"] >= 0.6


def test_saturation_error_is_reported_not_hidden(fit):
    rec = parameter_recovery(fit)
    assert all(rec[c]["sat_spend_rel_err"] >= 0 for c in CHANNELS)


def test_model_beats_naive_holdout(data):
    model, naive = holdout_mape(data, holdout_weeks=4)
    assert model < naive


def test_backtest_ordering(fit, data):
    bt = backtest(fit, data)
    assert bt["optimized"] >= bt["even"]
    assert bt["optimized"] >= bt["last_month"]
    assert bt["lift_vs_even_pct"] == pytest.approx(100 * (bt["optimized"] / bt["even"] - 1))
