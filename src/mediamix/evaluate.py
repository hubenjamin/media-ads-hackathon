"""Evaluation on synthetic data with known ground truth."""
from __future__ import annotations

from typing import Dict, Tuple

import numpy as np
from scipy.stats import spearmanr

from mediamix.curves import ChannelParams, marginal_roi, saturation_spend, steady_response
from mediamix.fit import FitResult, fit_mmm, predict
from mediamix.optimize import AWARENESS_CHANNELS, AWARENESS_FLOOR_SHARE, allocate, bounds_from
from mediamix.simulate import CHANNELS, TRUE_PARAMS, WEEKLY_BUDGET, Dataset


def parameter_recovery(
    fit: FitResult,
    true: Dict[str, ChannelParams] = TRUE_PARAMS,
    weekly_budget: float = WEEKLY_BUDGET,
) -> Dict[str, Dict[str, float]]:
    """Per channel: relative errors of saturation spend and marginal ROI (at the even split).

    `_rank_corr_marginal_roi` is the Spearman correlation of fitted vs true marginal ROI across channels.
    Saturation spend (80% of vmax) depends on the curve ceiling and is weakly identified; marginal ROI
    and channel ranking are what the allocation actually uses.
    """
    even = weekly_budget / len(CHANNELS)
    out = {}
    for c in CHANNELS:
        ts, fs = saturation_spend(true[c]), saturation_spend(fit.params[c])
        tm, fm = marginal_roi(even, true[c]), marginal_roi(even, fit.params[c])
        out[c] = {
            "sat_spend_rel_err": abs(fs - ts) / ts,
            "marginal_roi_rel_err": abs(fm - tm) / tm,
        }
    true_m = [marginal_roi(even, true[c]) for c in CHANNELS]
    fit_m = [marginal_roi(even, fit.params[c]) for c in CHANNELS]
    out["_rank_corr_marginal_roi"] = float(spearmanr(true_m, fit_m)[0])
    return out


def _slice(data: Dataset, a: int, b: int) -> Dataset:
    return Dataset(
        {c: v[a:b] for c, v in data.spend.items()},
        data.revenue[a:b],
        data.baseline[a:b],
        {c: v[a:b] for c, v in data.platform_revenue.items()},
        {c: v[a:b] for c, v in data.true_contrib.items()},
    )


def holdout_mape(data: Dataset, holdout_weeks: int = 4) -> Tuple[float, float]:
    """(model MAPE, naive trailing-4-week-mean MAPE) on the final `holdout_weeks`."""
    n = len(data.revenue)
    cut = n - holdout_weeks
    fit = fit_mmm(_slice(data, 0, cut), n_boot=0, seed=0)
    pred = predict(fit, data.spend)[cut:]
    actual = data.revenue[cut:]
    model = float(np.mean(np.abs(pred - actual) / actual))
    naive_pred = float(np.mean(data.revenue[cut - 4: cut]))
    naive = float(np.mean(np.abs(naive_pred - actual) / actual))
    return model, naive


def _true_revenue(alloc: Dict[str, float]) -> float:
    return sum(steady_response(alloc[c], TRUE_PARAMS[c]) for c in CHANNELS)


def backtest(fit: FitResult, data: Dataset, weekly_budget: float = WEEKLY_BUDGET) -> Dict[str, float]:
    """Channel-attributable weekly revenue of each allocation, evaluated under TRUE_PARAMS."""
    floors = {c: AWARENESS_FLOOR_SHARE for c in AWARENESS_CHANNELS}
    lo, hi = bounds_from(CHANNELS, weekly_budget, floor_share=floors)
    opt = allocate(fit.params, weekly_budget, lo, hi).x
    even = {c: weekly_budget / len(CHANNELS) for c in CHANNELS}
    recent = {c: float(np.mean(data.spend[c][-4:])) for c in CHANNELS}
    scale = weekly_budget / sum(recent.values())
    last_month = {c: v * scale for c, v in recent.items()}
    out = {"optimized": _true_revenue(opt), "even": _true_revenue(even), "last_month": _true_revenue(last_month)}
    out["lift_vs_even_pct"] = 100.0 * (out["optimized"] / out["even"] - 1.0)
    return out
