"""Joint adstock + Hill fit on total revenue, with residual-bootstrap bands."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Dict, List, Tuple

import numpy as np
from scipy.optimize import least_squares

from mediamix.curves import ChannelParams, adstock, hill, steady_response
from mediamix.simulate import CHANNELS, Dataset, baseline_series

FIXED_S = 0.8
PRIOR = ChannelParams(0.0, 1.0, FIXED_S, 0.0)

# Priors (standard MMM practice; unconstrained, ~20 free parameters on 52 noisy weeks are not identified):
# adstock decay per channel type, +/- THETA_WIDTH; organic (baseline intercept) share of mean revenue.
THETA_PRIOR = {"search": 0.2, "meta": 0.3, "tiktok": 0.3, "ctv": 0.5, "retail": 0.2}
THETA_WIDTH = 0.1
ORGANIC_SHARE = (0.25, 0.8)

# parameter scales (keep the optimizer well conditioned)
_VS, _KS, _B0S, _B1S, _BSS = 1e4, 1e3, 1e4, 1e2, 1e3


@dataclass
class FitResult:
    params: Dict[str, ChannelParams]
    baseline_coefs: Tuple[float, float, float, float]
    identified: Dict[str, bool]
    boot_params: List[Dict[str, ChannelParams]]


def _unpack(z: np.ndarray, chans: List[str]):
    params = {}
    for i, c in enumerate(chans):
        v, k, th = z[3 * i: 3 * i + 3]
        params[c] = ChannelParams(v * _VS, k * _KS, FIXED_S, th)
    b = z[3 * len(chans):]
    return params, (b[0] * _B0S, b[1] * _B1S, b[2] * _BSS, b[3] * _BSS)


def _model(z, chans, spend, t):
    params, coefs = _unpack(z, chans)
    y = baseline_series(t, coefs)
    for c in chans:
        p = params[c]
        y = y + hill(adstock(spend[c], p.theta), p.vmax, p.k, p.s)
    return y


def _solve(y, spend, t, chans, z0):
    lo, hi = [], []
    for c in chans:
        th = THETA_PRIOR[c]
        lo += [1e-3, 5e-2, max(0.0, th - THETA_WIDTH)]
        hi += [1e2, 1e2, th + THETA_WIDTH]
    m = float(np.mean(y))
    lo = np.r_[lo, [ORGANIC_SHARE[0] * m / _B0S, -np.inf, -np.inf, -np.inf]]
    hi = np.r_[hi, [ORGANIC_SHARE[1] * m / _B0S, np.inf, np.inf, np.inf]]
    z0 = np.clip(z0, lo + 1e-9, hi - 1e-9)
    sol = least_squares(lambda z: _model(z, chans, spend, t) - y, z0, bounds=(lo, hi), x_scale="jac")
    return sol.x


def _z0(y, spend, chans):
    z = []
    for c in chans:
        pos = spend[c][spend[c] > 0]
        z += [0.5 * y.mean() / len(chans) / _VS, max(np.median(pos), 50.0) / _KS, 0.3]
    return np.array(z + [0.5 * y.mean() / _B0S, 0.0, 0.0, 0.0])


def fit_mmm(data: Dataset, n_boot: int = 30, seed: int = 0) -> FitResult:
    y = np.asarray(data.revenue, dtype=float)
    t = np.arange(len(y), dtype=float)
    identified = {c: bool(np.any(np.asarray(data.spend[c]) > 0)) for c in CHANNELS}
    chans = [c for c in CHANNELS if identified[c]]
    spend = {c: np.asarray(data.spend[c], dtype=float) for c in chans}

    z = _solve(y, spend, t, chans, _z0(y, spend, chans))
    params, coefs = _unpack(z, chans)
    fitted = _model(z, chans, spend, t)
    resid = y - fitted

    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(n_boot):
        yb = fitted + rng.choice(resid, size=len(resid), replace=True)
        zb = _solve(yb, spend, t, chans, z)
        boots.append(_unpack(zb, chans)[0])

    full = {c: params.get(c, PRIOR) for c in CHANNELS}
    boot_full = [{c: b.get(c, PRIOR) for c in CHANNELS} for b in boots]
    return FitResult(full, coefs, identified, boot_full)


def predict(fit: FitResult, spend: Dict[str, np.ndarray], start_week: int = 0) -> np.ndarray:
    n = len(next(iter(spend.values())))
    y = baseline_series(start_week + np.arange(n), fit.baseline_coefs)
    for c in CHANNELS:
        if not fit.identified[c]:
            continue
        p = fit.params[c]
        y = y + hill(adstock(np.asarray(spend[c], dtype=float), p.theta), p.vmax, p.k, p.s)
    return y


def curve_band(fit: FitResult, channel: str, xs: np.ndarray) -> Tuple[np.ndarray, np.ndarray]:
    xs = np.atleast_1d(np.asarray(xs, dtype=float))
    point = np.array([steady_response(x, fit.params[channel]) for x in xs])
    if not fit.boot_params:
        return point, point
    ys = np.array([[steady_response(x, b[channel]) for x in xs] for b in fit.boot_params])
    lo = np.minimum(np.percentile(ys, 10, axis=0), point)
    hi = np.maximum(np.percentile(ys, 90, axis=0), point)
    return lo, hi


def rel_band_width(fit: FitResult, channel: str, x: float) -> float:
    lo, hi = curve_band(fit, channel, np.array([x]))
    point = steady_response(x, fit.params[channel])
    return float((hi[0] - lo[0]) / point) if point > 0 else 0.0
