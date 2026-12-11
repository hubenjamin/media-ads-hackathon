"""Adstock + Hill response curves (concave when s <= 1)."""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class ChannelParams:
    vmax: float
    k: float
    s: float
    theta: float


def adstock(spend: np.ndarray, theta: float) -> np.ndarray:
    """Geometric carry-over: a_t = x_t + theta * a_{t-1}."""
    spend = np.asarray(spend, dtype=float)
    out = np.empty_like(spend)
    carry = 0.0
    for i, x in enumerate(spend):
        carry = x + theta * carry
        out[i] = carry
    return out


def hill(a, vmax, k, s):
    a = np.asarray(a, dtype=float)
    return vmax * a**s / (k**s + a**s)


def steady_response(x: float, p: ChannelParams) -> float:
    """Weekly revenue at constant weekly spend x."""
    return float(hill(x / (1.0 - p.theta), p.vmax, p.k, p.s))


def marginal_roi(x: float, p: ChannelParams) -> float:
    """d steady_response / dx."""
    a = x / (1.0 - p.theta)
    ks = p.k**p.s
    return float(p.vmax * p.s * ks * a ** (p.s - 1.0) / (ks + a**p.s) ** 2 / (1.0 - p.theta))


def saturation_spend(p: ChannelParams) -> float:
    """Weekly spend at which response reaches 80% of vmax."""
    return float(p.k * 4.0 ** (1.0 / p.s) * (1.0 - p.theta))
