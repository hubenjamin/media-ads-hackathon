import numpy as np
import pytest

from mediamix.curves import (
    ChannelParams,
    adstock,
    hill,
    marginal_roi,
    saturation_spend,
    steady_response,
)

P = ChannelParams(30000, 4000, 0.8, 0.3)


def test_adstock_geometric():
    out = adstock(np.array([1.0, 0.0, 0.0]), 0.5)
    assert np.allclose(out, [1.0, 0.5, 0.25])


def test_hill_half_at_k():
    assert hill(4000.0, 30000.0, 4000.0, 0.8) == pytest.approx(15000.0)


def test_marginal_roi_matches_numeric():
    x, h = 3000.0, 1e-3
    numeric = (steady_response(x + h, P) - steady_response(x - h, P)) / (2 * h)
    assert marginal_roi(x, P) == pytest.approx(numeric, rel=1e-4)


def test_saturation_spend_hits_80pct():
    x = saturation_spend(P)
    assert steady_response(x, P) == pytest.approx(0.8 * P.vmax, abs=1e-6)


def test_marginal_roi_decreasing():
    xs = np.linspace(100, 50000, 200)
    m = np.array([marginal_roi(x, P) for x in xs])
    assert np.all(np.diff(m) < 0)
