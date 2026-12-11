import numpy as np
import pytest

from mediamix.curves import steady_response
from mediamix.optimize import (
    InfeasibleError,
    allocate,
    bounds_from,
    caps_from_uncertainty,
    round_to_dollars,
)
from mediamix.simulate import CHANNELS, TRUE_PARAMS

B = 18750.0


def _bounds(budget=B, **kw):
    return bounds_from(CHANNELS, budget, **kw)


def test_equal_marginal_roi_for_unclipped():
    lo, hi = _bounds()
    a = allocate(TRUE_PARAMS, B, lo, hi)
    free = [c for c in CHANNELS if lo[c] + 1e-6 < a.x[c] < hi[c] - 1e-6]
    assert len(free) >= 2
    m = [a.marginal_roi[c] for c in free]
    assert max(m) == pytest.approx(min(m), rel=1e-3)


def test_beats_even_split():
    lo, hi = _bounds()
    a = allocate(TRUE_PARAMS, B, lo, hi)
    even = sum(steady_response(B / 5, TRUE_PARAMS[c]) for c in CHANNELS)
    assert a.revenue > even


def test_respects_bounds():
    lo, hi = _bounds(floor_share={"ctv": 0.10, "tiktok": 0.10})
    a = allocate(TRUE_PARAMS, B, lo, hi)
    assert a.x["ctv"] >= 0.10 * B - 1e-6
    assert a.x["tiktok"] >= 0.10 * B - 1e-6
    assert sum(a.x.values()) == pytest.approx(B, abs=1e-6)


def test_infeasible_floors_raise():
    lo, hi = _bounds(floor_share={c: 0.24 for c in CHANNELS})
    with pytest.raises(InfeasibleError):
        allocate(TRUE_PARAMS, B, lo, hi)


def test_infeasible_caps_raise():
    lo = {c: 0.0 for c in CHANNELS}
    hi = {c: 1000.0 for c in CHANNELS}
    with pytest.raises(InfeasibleError):
        allocate(TRUE_PARAMS, B, lo, hi)


def test_saturated_flag():
    big = 5_000_000.0
    lo, hi = _bounds(budget=big)
    a = allocate(TRUE_PARAMS, big, lo, hi)
    assert a.saturated is True
    assert sum(a.x.values()) == pytest.approx(big, abs=1e-6)


def test_margin_sets_break_even():
    found = None
    for mult in np.linspace(0.5, 4.0, 60):
        budget = B * mult
        lo, hi = _bounds(budget=budget)
        a = allocate(TRUE_PARAMS, budget, lo, hi, margin=1.0)
        if 1.0 < a.lam < 1 / 0.65:
            found = (budget, lo, hi, a)
            break
    assert found, "no budget put the optimum between break-even 1.0 and 1/0.65"
    budget, lo, hi, a1 = found
    a65 = allocate(TRUE_PARAMS, budget, lo, hi, margin=0.65)
    assert a1.saturated is False and a65.saturated is True
    assert a65.x == pytest.approx(a1.x)
    assert a65.profit == pytest.approx(0.65 * a65.revenue - budget)
    for bad in (0.0, 1.2):
        with pytest.raises(ValueError):
            allocate(TRUE_PARAMS, budget, lo, hi, margin=bad)


def test_per_channel_caps():
    base = {c: B / 5 for c in CHANNELS}
    caps = {c: 0.20 for c in CHANNELS}
    caps["meta"] = 0.10
    lo, hi = _bounds(baseline=base, cap_pct=caps)
    a = allocate(TRUE_PARAMS, B, lo, hi)
    for c in CHANNELS:
        assert abs(a.x[c] - base[c]) <= caps[c] * base[c] + 1e-6


def test_caps_from_uncertainty():
    caps = caps_from_uncertainty({"a": 0.6, "b": 0.3})
    assert caps == {"a": 0.10, "b": 0.20}


def test_rounding_sums_exactly():
    rng = np.random.default_rng(1)
    for _ in range(50):
        budget = int(rng.integers(1000, 200000))
        w = rng.dirichlet(np.ones(5)) * budget
        out = round_to_dollars(dict(zip(CHANNELS, w)), budget)
        assert sum(out.values()) == budget
        assert all(isinstance(v, int) for v in out.values())


def test_uncertainty_threshold_is_relative_to_peers():
    from mediamix.optimize import uncertainty_threshold

    widths = {"a": 2.75, "b": 0.87, "c": 1.03, "d": 0.66, "e": 0.82}
    assert uncertainty_threshold(widths) == pytest.approx(1.25 * 0.87)
    assert uncertainty_threshold({"a": 0.1, "b": 0.2}) == 0.5  # floor when all channels are tight
    caps = caps_from_uncertainty(widths, threshold=uncertainty_threshold(widths))
    assert [c for c, v in caps.items() if v == 0.10] == ["a"]


def test_min_above_max_for_one_channel_raises():
    lo = {c: 0.0 for c in CHANNELS}
    hi = {c: B for c in CHANNELS}
    lo["search"], hi["search"] = 5000.0, 3000.0  # sums are fine, this channel is not
    with pytest.raises(InfeasibleError):
        allocate(TRUE_PARAMS, B, lo, hi)
