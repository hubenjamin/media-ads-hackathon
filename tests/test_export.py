import json

import pytest

from mediamix.export import build_bundle
from mediamix.simulate import CHANNELS


@pytest.fixture(scope="module")
def bundle():
    return build_bundle(seed=7, margin=0.65, n_boot=8)


def test_bundle_schema(bundle):
    assert bundle["meta"]["channels"] == CHANNELS
    assert bundle["meta"]["budget_weekly"] == 18750
    assert bundle["meta"]["margin"] == 0.65
    assert len(bundle["rounds"]) == 2
    for r in bundle["rounds"]:
        assert set(r["fit"]) == set(CHANNELS)
        assert all(len(r["curves"][c]) == 41 for c in CHANNELS)
        for key in ("allocation", "even_allocation", "saturation_spend", "marginal_roi_even",
                    "platform_roas", "incremental_roi", "overcredit_ratio", "caps"):
            assert key in r
    assert {"recovery", "holdout", "backtest", "robustness", "paid_credit_ratio"} <= set(bundle["eval"])
    assert {"wins_vs_even", "n", "median_lift_pct"} <= set(bundle["eval"]["robustness"])
    assert len(bundle["grid"]) == 11
    json.dumps(bundle)  # must be JSON serializable


def test_allocations_sum_to_budget(bundle):
    for r in bundle["rounds"]:
        assert sum(r["allocation"].values()) == 18750
        assert sum(r["even_allocation"].values()) == 18750
    for g in bundle["grid"]:
        assert sum(g["allocation"].values()) == g["budget_weekly"]


def test_round2_respects_cap(bundle):
    r1, r2 = bundle["rounds"]
    assert r1["caps"] == {}
    assert set(r2["caps"].values()) <= {0.20, 0.10}
    for c in CHANNELS:
        base = r1["allocation"][c]
        assert abs(r2["allocation"][c] - base) <= r2["caps"][c] * base + 1.0


def test_geo_test_matches_tight_caps(bundle):
    r2 = bundle["rounds"][1]
    assert sorted(r2["geo_test_channels"]) == sorted(c for c, v in r2["caps"].items() if v == 0.10)


def test_headline_positive(bundle):
    assert bundle["rounds"][0]["lift_pct"] > 0


def test_profit_fields(bundle):
    r = bundle["rounds"][0]
    assert r["profit_optimized"] >= r["profit_even"]
    assert "profit_lift_pct" in r


def test_overcredit_flags_search(bundle):
    assert bundle["rounds"][0]["overcredit_ratio"]["search"] > 1.5


def test_uncertainty_flags_discriminate(bundle):
    r1, r2 = bundle["rounds"]
    assert 0 < len(r2["geo_test_channels"]) < len(CHANNELS)
    assert 0 < len(r1["geo_test_channels"]) < len(CHANNELS)


def test_demo_plan_is_not_saturated(bundle):
    assert bundle["rounds"][0]["saturated"] is False


def test_zero_spend_channel_still_exports():
    import json

    import numpy as np

    from mediamix.export import _round_record
    from mediamix.fit import fit_mmm
    from mediamix.simulate import simulate

    d = simulate(52, seed=3)
    d.spend["ctv"] = np.zeros(52)
    f = fit_mmm(d, n_boot=2, seed=0)
    rec = _round_record(1, f, d, {c: 3750.0 for c in CHANNELS}, {}, 0.65, 52)
    assert rec["platform_roas"]["ctv"] is None
    assert rec["incremental_roi"]["ctv"] is None
    assert rec["true_overcredit_ratio"]["ctv"] is None
    json.dumps(rec)


def test_true_overcredit_ratio_is_ground_truth(bundle):
    t = bundle["rounds"][0]["true_overcredit_ratio"]
    assert t["search"] == pytest.approx(2.3, abs=0.4)
    assert t["ctv"] < 1.0
