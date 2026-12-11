"""Synthetic media data with hidden true curves."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, Optional

import numpy as np

from mediamix.curves import ChannelParams, adstock, hill

CHANNELS = ["search", "meta", "tiktok", "ctv", "retail"]

# search saturates earliest, ctv latest; theta = carry-over, s <= 1 keeps curves concave.
TRUE_PARAMS: Dict[str, ChannelParams] = {
    "search": ChannelParams(vmax=42000.0, k=700.0, s=0.8, theta=0.1),
    "meta": ChannelParams(vmax=114000.0, k=6000.0, s=0.8, theta=0.3),
    "tiktok": ChannelParams(vmax=60000.0, k=12000.0, s=0.7, theta=0.4),
    "ctv": ChannelParams(vmax=180000.0, k=12000.0, s=0.9, theta=0.6),
    "retail": ChannelParams(vmax=78000.0, k=3500.0, s=0.8, theta=0.2),
}

# Platform-reported revenue = true contribution * this factor.
OVERCREDIT: Dict[str, float] = {"search": 2.3, "meta": 1.5, "tiktok": 1.2, "ctv": 0.8, "retail": 1.1}

# (intercept, weekly trend, sin coef, cos coef); seasonal period is 52 weeks.
TRUE_BASELINE = (60000.0, 225.0, 6000.0, 0.0)

WEEKLY_BUDGET = 18750.0


def baseline_series(t: np.ndarray, coefs=TRUE_BASELINE) -> np.ndarray:
    t = np.asarray(t, dtype=float)
    b0, b1, bs, bc = coefs
    w = 2.0 * math.pi * t / 52.0
    return b0 + b1 * t + bs * np.sin(w) + bc * np.cos(w)


@dataclass
class Dataset:
    spend: Dict[str, np.ndarray]
    revenue: np.ndarray
    baseline: np.ndarray
    platform_revenue: Dict[str, np.ndarray]
    true_contrib: Dict[str, np.ndarray]


def simulate(
    weeks: int,
    seed: int,
    base_alloc: Optional[Dict[str, float]] = None,
    start_week: int = 0,
    prior_spend: Optional[Dict[str, np.ndarray]] = None,
    spend_sigma: float = 0.6,
) -> Dataset:
    """Simulate `weeks` weeks starting at week index `start_week`.

    `prior_spend` (earlier weeks, same channels) supplies adstock carry-over so a
    later round continues the earlier one.
    """
    rng = np.random.default_rng(seed)
    base = base_alloc or {c: WEEKLY_BUDGET / len(CHANNELS) for c in CHANNELS}
    spend = {c: base[c] * rng.lognormal(0.0, spend_sigma, weeks) for c in CHANNELS}
    contrib = {}
    for c in CHANNELS:
        p = TRUE_PARAMS[c]
        prior = np.asarray(prior_spend[c], dtype=float) if prior_spend else np.empty(0)
        a = adstock(np.concatenate([prior, spend[c]]), p.theta)[len(prior):]
        contrib[c] = hill(a, p.vmax, p.k, p.s)
    baseline = baseline_series(start_week + np.arange(weeks))
    signal = baseline + sum(contrib.values())
    revenue = signal + rng.normal(0.0, 0.03 * signal.mean(), weeks)
    platform = {c: contrib[c] * OVERCREDIT[c] * rng.lognormal(0.0, 0.1, weeks) for c in CHANNELS}
    return Dataset(spend, revenue, baseline, platform, contrib)
