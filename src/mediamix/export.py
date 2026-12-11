"""Build the single bundle.json that the dashboard and Oasis agents consume."""
from __future__ import annotations

from typing import Dict, List

import numpy as np

from mediamix.curves import adstock, hill, marginal_roi, saturation_spend, steady_response
from mediamix.evaluate import backtest, holdout_mape, parameter_recovery
from mediamix.fit import FitResult, curve_band, fit_mmm, rel_band_width
from mediamix.optimize import (
    AWARENESS_CHANNELS,
    AWARENESS_FLOOR_SHARE,
    allocate,
    bounds_from,
    caps_from_uncertainty,
    round_to_dollars,
    uncertainty_threshold,
)
from mediamix.simulate import CHANNELS, WEEKLY_BUDGET, Dataset, baseline_series, simulate

FLIGHT_WEEKS = 8
SHIFT_CAP_DEFAULT = 0.20
SHIFT_CAP_TIGHT = 0.10
GRID_MULTIPLIERS = [round(0.5 + 0.1 * i, 1) for i in range(11)]
ROBUSTNESS_SEEDS = list(range(10))


def _floors() -> Dict[str, float]:
    return {c: AWARENESS_FLOOR_SHARE for c in AWARENESS_CHANNELS}


def _channel_revenue(fit: FitResult, alloc: Dict[str, float]) -> float:
    return sum(steady_response(alloc[c], fit.params[c]) for c in CHANNELS if fit.identified[c])


def _concat(a: Dataset, b: Dataset) -> Dataset:
    cat = lambda x, y: np.concatenate([x, y])
    return Dataset(
        {c: cat(a.spend[c], b.spend[c]) for c in CHANNELS},
        cat(a.revenue, b.revenue),
        cat(a.baseline, b.baseline),
        {c: cat(a.platform_revenue[c], b.platform_revenue[c]) for c in CHANNELS},
        {c: cat(a.true_contrib[c], b.true_contrib[c]) for c in CHANNELS},
    )


def _round_record(n: int, fit: FitResult, data: Dataset, alloc_x: Dict[str, float], caps: Dict[str, float],
                  margin: float, start_week: int) -> dict:
    B = WEEKLY_BUDGET
    lo, hi = bounds_from(CHANNELS, B, floor_share=_floors())
    even = {c: B / len(CHANNELS) for c in CHANNELS}
    alloc = round_to_dollars(alloc_x, int(B))
    rev_opt = _channel_revenue(fit, alloc_x)
    rev_even = _channel_revenue(fit, even)
    base_wk = float(np.mean(baseline_series(np.arange(start_week, start_week + FLIGHT_WEEKS), fit.baseline_coefs)))
    profit_opt, profit_even = margin * rev_opt - B, margin * rev_even - B
    lam_check = allocate(fit.params, B, lo, hi, margin=margin)
    xs = np.linspace(0.0, 2 * B, 41)
    curves, plat, incr, ratio, true_ratio = {}, {}, {}, {}, {}
    for c in CHANNELS:
        p = fit.params[c]
        lo_b, hi_b = curve_band(fit, c, xs)
        curves[c] = [{"x": float(x), "y": steady_response(x, p), "lo": float(l), "hi": float(h)}
                     for x, l, h in zip(xs, lo_b, hi_b)]
        spend_total = float(np.sum(data.spend[c]))
        if spend_total <= 0:  # channel never ran in the history: nothing to attribute
            plat[c], incr[c], ratio[c], true_ratio[c] = None, None, None, None
            continue
        plat[c] = float(np.sum(data.platform_revenue[c])) / spend_total
        true_contrib_total = float(np.sum(data.true_contrib[c]))
        true_ratio[c] = float(np.sum(data.platform_revenue[c])) / true_contrib_total if true_contrib_total > 0 else None
        if fit.identified[c]:
            contrib = hill(adstock(data.spend[c], p.theta), p.vmax, p.k, p.s).sum()
            incr[c] = float(contrib) / spend_total
            ratio[c] = plat[c] / incr[c] if incr[c] > 0 else None
        else:
            incr[c], ratio[c] = None, None
    return {
        "round": n,
        "identified": dict(fit.identified),
        "fit": {c: {"vmax": fit.params[c].vmax, "k": fit.params[c].k, "s": fit.params[c].s,
                    "theta": fit.params[c].theta} for c in CHANNELS},
        "baseline": [float(v) for v in fit.baseline_coefs],
        "saturation_spend": {c: saturation_spend(fit.params[c]) for c in CHANNELS},
        "marginal_roi_even": {c: marginal_roi(B / len(CHANNELS), fit.params[c]) for c in CHANNELS},
        "curves": curves,
        "allocation": alloc,
        "even_allocation": round_to_dollars(even, int(B)),
        "revenue_optimized": rev_opt,
        "revenue_even": rev_even,
        "lift_pct": 100.0 * (rev_opt / rev_even - 1.0),
        "lift_pct_total": 100.0 * ((rev_opt + base_wk) / (rev_even + base_wk) - 1.0),
        "profit_optimized": profit_opt,
        "profit_even": profit_even,
        "profit_lift_pct": 100.0 * (profit_opt - profit_even) / abs(profit_even) if profit_even else None,
        "caps": caps,
        "saturated": bool(lam_check.saturated),
        "platform_roas": plat,
        "incremental_roi": incr,
        "overcredit_ratio": ratio,
        "true_overcredit_ratio": true_ratio,  # synthetic ground truth, for the eval panel only
        "geo_test_channels": [],
    }


def _paid_credit_ratio(fit: FitResult, data: Dataset) -> float:
    """Fitted paid contribution over true paid contribution on the history (1.0 = no bias)."""
    fitted = sum(hill(adstock(data.spend[c], fit.params[c].theta), fit.params[c].vmax, fit.params[c].k,
                      fit.params[c].s).sum() for c in CHANNELS if fit.identified[c])
    return float(fitted / sum(v.sum() for v in data.true_contrib.values()))


def _robustness(margin: float) -> dict:
    lifts: List[float] = []
    for s in ROBUSTNESS_SEEDS:
        d = simulate(52, seed=s)
        f = fit_mmm(d, n_boot=0, seed=0)
        lifts.append(backtest(f, d)["lift_vs_even_pct"])
    return {"n": len(lifts), "wins_vs_even": int(sum(l > 0 for l in lifts)),
            "median_lift_pct": float(np.median(lifts)), "lifts_pct": [float(l) for l in lifts]}


def build_bundle(seed: int = 7, margin: float = 0.65, n_boot: int = 30) -> dict:
    B = WEEKLY_BUDGET
    lo, hi = bounds_from(CHANNELS, B, floor_share=_floors())

    data1 = simulate(52, seed)
    fit1 = fit_mmm(data1, n_boot=n_boot, seed=0)
    a1 = allocate(fit1.params, B, lo, hi, margin=margin)
    r1 = _round_record(1, fit1, data1, a1.x, {}, margin, start_week=52)
    w1 = {c: rel_band_width(fit1, c, a1.x[c]) for c in CHANNELS if fit1.identified[c]}
    r1["geo_test_channels"] = [c for c, w in w1.items() if w > uncertainty_threshold(w1)]

    alloc1 = {c: float(r1["allocation"][c]) for c in CHANNELS}
    data2 = simulate(2, seed + 1000, base_alloc=alloc1, start_week=52, prior_spend=data1.spend)
    both = _concat(data1, data2)
    fit2 = fit_mmm(both, n_boot=n_boot, seed=0)
    widths = {c: rel_band_width(fit2, c, alloc1[c]) if fit2.identified[c] else 0.0 for c in CHANNELS}
    caps = caps_from_uncertainty(widths, SHIFT_CAP_DEFAULT, SHIFT_CAP_TIGHT,
                                 uncertainty_threshold({c: w for c, w in widths.items() if fit2.identified[c]}))
    lo2, hi2 = bounds_from(CHANNELS, B, floor_share=_floors(), baseline=alloc1, cap_pct=caps)
    a2 = allocate(fit2.params, B, lo2, hi2, margin=margin)
    r2 = _round_record(2, fit2, both, a2.x, caps, margin, start_week=54)
    r2["geo_test_channels"] = [c for c, v in caps.items() if v == SHIFT_CAP_TIGHT]

    rec = parameter_recovery(fit1)
    model_mape, naive_mape = holdout_mape(data1, holdout_weeks=4)
    grid = []
    for m in GRID_MULTIPLIERS:
        budget = B * m
        glo, ghi = bounds_from(CHANNELS, budget, floor_share=_floors())
        ga = allocate(fit1.params, budget, glo, ghi, margin=margin)
        grid.append({"budget_weekly": int(round(budget)),
                     "allocation": round_to_dollars(ga.x, int(round(budget))),
                     "revenue": ga.revenue})

    return {
        "meta": {"channels": list(CHANNELS), "budget_weekly": int(B), "flight_weeks": FLIGHT_WEEKS,
                 "awareness_floor_share": AWARENESS_FLOOR_SHARE, "shift_cap_default": SHIFT_CAP_DEFAULT,
                 "shift_cap_tight": SHIFT_CAP_TIGHT, "margin": margin, "seed": seed,
                 "synthetic": True},
        "rounds": [r1, r2],
        "eval": {"recovery": rec, "holdout": {"model": model_mape, "naive": naive_mape},
                 "backtest": backtest(fit1, data1), "robustness": _robustness(margin),
                 "paid_credit_ratio": _paid_credit_ratio(fit1, data1)},
        "grid": grid,
    }
