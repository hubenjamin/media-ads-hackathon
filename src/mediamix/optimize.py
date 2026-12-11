"""Equal-marginal-ROI budget allocation under per-channel bounds."""
from __future__ import annotations

import math
from dataclasses import dataclass
from typing import Dict, List, Optional, Tuple

from mediamix.curves import ChannelParams, marginal_roi, steady_response


class InfeasibleError(ValueError):
    pass


@dataclass
class Allocation:
    x: Dict[str, float]
    marginal_roi: Dict[str, float]
    lam: float
    revenue: float
    profit: float
    saturated: bool


def _spend_at(lam: float, p: ChannelParams, lo: float, hi: float) -> float:
    """Spend in [lo, hi] where marginal ROI equals lam (clipped)."""
    if lo >= hi:
        return lo
    if marginal_roi(max(lo, 1e-9), p) <= lam:
        return lo
    if marginal_roi(hi, p) >= lam:
        return hi
    a, b = max(lo, 1e-9), hi
    for _ in range(100):
        mid = 0.5 * (a + b)
        if marginal_roi(mid, p) > lam:
            a = mid
        else:
            b = mid
    return 0.5 * (a + b)


def allocate(
    params: Dict[str, ChannelParams],
    budget: float,
    lo: Dict[str, float],
    hi: Dict[str, float],
    margin: float = 0.65,
) -> Allocation:
    if not (0.0 < margin <= 1.0):
        raise ValueError("margin must be in (0, 1]")
    chans = list(params)
    for c in chans:
        if lo[c] > hi[c] + 1e-9:
            raise InfeasibleError(f"{c}: minimum exceeds maximum")
    if sum(lo[c] for c in chans) > budget + 1e-9:
        raise InfeasibleError("sum of channel minimums exceeds budget")
    if sum(hi[c] for c in chans) < budget - 1e-9:
        raise InfeasibleError("sum of channel maximums is below budget")

    def total(lam: float) -> float:
        return sum(_spend_at(lam, params[c], lo[c], hi[c]) for c in chans)

    a, b = math.log(1e-15), math.log(1e9)  # total(lam) decreases in lam
    for _ in range(200):
        mid = 0.5 * (a + b)
        if total(math.exp(mid)) > budget:
            a = mid
        else:
            b = mid
    lam = math.exp(0.5 * (a + b))
    x = {c: _spend_at(lam, params[c], lo[c], hi[c]) for c in chans}

    gap = budget - sum(x.values())  # absorb bisection residue
    for c in sorted(chans, key=lambda c: -(hi[c] - x[c]) if gap > 0 else -(x[c] - lo[c])):
        room = (hi[c] - x[c]) if gap > 0 else (x[c] - lo[c])
        step = min(abs(gap), room)
        x[c] += math.copysign(step, gap)
        gap -= math.copysign(step, gap)
        if abs(gap) < 1e-12:
            break

    revenue = sum(steady_response(x[c], params[c]) for c in chans)
    return Allocation(
        x=x,
        marginal_roi={c: marginal_roi(max(x[c], 1e-9), params[c]) for c in chans},
        lam=lam,
        revenue=revenue,
        profit=margin * revenue - sum(x.values()),
        saturated=lam < 1.0 / margin,
    )


def bounds_from(
    channels: List[str],
    budget: float,
    floor_share: Optional[Dict[str, float]] = None,
    max_share: Optional[Dict[str, float]] = None,
    baseline: Optional[Dict[str, float]] = None,
    cap_pct: Optional[Dict[str, float]] = None,
) -> Tuple[Dict[str, float], Dict[str, float]]:
    floor_share, max_share, cap_pct = floor_share or {}, max_share or {}, cap_pct or {}
    lo, hi = {}, {}
    for c in channels:
        lo_c = floor_share.get(c, 0.0) * budget
        hi_c = max_share.get(c, 1.0) * budget
        if baseline is not None and c in cap_pct:
            lo_c = max(lo_c, baseline[c] * (1.0 - cap_pct[c]))
            hi_c = min(hi_c, baseline[c] * (1.0 + cap_pct[c]))
        lo[c], hi[c] = lo_c, hi_c
    return lo, hi


def caps_from_uncertainty(
    rel_band_width: Dict[str, float],
    default: float = 0.20,
    tight: float = 0.10,
    threshold: float = 0.5,
) -> Dict[str, float]:
    return {c: (tight if w > threshold else default) for c, w in rel_band_width.items()}


def uncertainty_threshold(rel_band_width: Dict[str, float], floor: float = 0.5, factor: float = 1.25) -> float:
    """A channel is 'wide' when its band is well above the median channel's (never below `floor`)."""
    vals = sorted(rel_band_width.values())
    n = len(vals)
    median = vals[n // 2] if n % 2 else 0.5 * (vals[n // 2 - 1] + vals[n // 2])
    return max(floor, factor * median)


def round_to_dollars(x: Dict[str, float], budget: int) -> Dict[str, int]:
    """Largest-remainder rounding so the result sums exactly to `budget`."""
    floors = {c: int(math.floor(v)) for c, v in x.items()}
    remainder = int(budget) - sum(floors.values())
    order = sorted(x, key=lambda c: x[c] - floors[c], reverse=True)
    for i in range(abs(remainder)):
        floors[order[i % len(order)]] += 1 if remainder > 0 else -1
    return floors


# Awareness goal in a brief = minimum spend on upper-funnel channels.
AWARENESS_CHANNELS = ("ctv", "tiktok")
AWARENESS_FLOOR_SHARE = 0.10
