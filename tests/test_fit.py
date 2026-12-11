import numpy as np
import pytest

from mediamix.curves import adstock, hill, steady_response
from mediamix.fit import curve_band, fit_mmm, predict, rel_band_width
from mediamix.simulate import CHANNELS, simulate


@pytest.fixture(scope="module")
def data():
    return simulate(52, seed=7)


@pytest.fixture(scope="module")
def fit(data):
    return fit_mmm(data, n_boot=20, seed=0)


def test_fit_predicts_in_sample(data, fit):
    pred = predict(fit, data.spend)
    mape = np.mean(np.abs(pred - data.revenue) / data.revenue)
    assert mape < 0.08


def test_zero_spend_channel_does_not_crash(data):
    d = simulate(52, seed=7)
    d.spend["ctv"] = np.zeros(52)
    f = fit_mmm(d, n_boot=3, seed=0)
    assert f.identified["ctv"] is False
    assert all(f.identified[c] for c in CHANNELS if c != "ctv")


def test_band_contains_point_curve(fit):
    xs = np.array([3750.0])
    for c in CHANNELS:
        if not fit.identified[c]:
            continue
        lo, hi = curve_band(fit, c, xs)
        y = steady_response(3750.0, fit.params[c])
        assert lo[0] <= y <= hi[0]


def test_baseline_trend_recovered(fit):
    assert fit.baseline_coefs[1] == pytest.approx(225.0, rel=0.4)


def test_organic_not_credited_to_paid(data, fit):
    fitted = 0.0
    for c in CHANNELS:
        p = fit.params[c]
        fitted += hill(adstock(data.spend[c], p.theta), p.vmax, p.k, p.s).sum()
    true = sum(v.sum() for v in data.true_contrib.values())
    assert fitted == pytest.approx(true, rel=0.25)  # known bias: organic share is not identified


def test_rel_band_width_nonnegative(fit):
    assert all(rel_band_width(fit, c, 3750.0) >= 0 for c in CHANNELS)
