import math

import numpy as np
import pytest

from mediamix.curves import steady_response
from mediamix.simulate import CHANNELS, TRUE_BASELINE, TRUE_PARAMS, simulate

WEEKLY = 18750.0


def test_shapes_and_determinism():
    a = simulate(30, seed=3)
    b = simulate(30, seed=3)
    assert list(a.spend) == CHANNELS
    assert all(len(v) == 30 for v in a.spend.values())
    assert len(a.revenue) == 30 and len(a.baseline) == 30
    assert np.array_equal(a.revenue, b.revenue)
    assert all(np.array_equal(a.spend[c], b.spend[c]) for c in CHANNELS)


def test_revenue_decomposes():
    d = simulate(52, seed=7)
    resid = d.revenue - d.baseline - sum(d.true_contrib.values())
    assert resid.std() < 0.05 * d.revenue.mean()


def test_baseline_continues_across_rounds():
    d = simulate(4, seed=7, start_week=52)
    expected = 60000 + 225 * 52 + 6000 * math.sin(2 * math.pi * 52 / 52)
    assert TRUE_BASELINE == (60000.0, 225.0, 6000.0, 0.0)
    assert d.baseline[0] == pytest.approx(expected)


def test_prior_spend_carries_adstock_over():
    heavy = {c: np.full(5, 50000.0) for c in CHANNELS}
    with_prior = simulate(2, seed=1, prior_spend=heavy)
    without = simulate(2, seed=1)
    assert sum(with_prior.true_contrib[c][0] for c in CHANNELS) > sum(
        without.true_contrib[c][0] for c in CHANNELS
    )


def test_even_split_is_suboptimal_under_truth():
    def total(alloc):
        return sum(steady_response(alloc[c], TRUE_PARAMS[c]) for c in CHANNELS)

    even = {c: WEEKLY / len(CHANNELS) for c in CHANNELS}
    rng = np.random.default_rng(0)
    best = 0.0
    for _ in range(200):
        w = rng.dirichlet(np.ones(len(CHANNELS))) * WEEKLY
        best = max(best, total(dict(zip(CHANNELS, w))))
    assert best > total(even)


def test_spend_sigma_widens_spend_range():
    narrow = simulate(200, seed=2, spend_sigma=0.2)
    wide = simulate(200, seed=2, spend_sigma=0.8)
    assert np.log(wide.spend["meta"]).std() > 2 * np.log(narrow.spend["meta"]).std()
