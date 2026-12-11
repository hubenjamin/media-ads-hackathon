"""Python twin of web/dashboard-logic.js: what-if scenarios on a bundle, and brief parsing."""
from __future__ import annotations

import re
from typing import Dict, Optional

from mediamix.curves import ChannelParams, steady_response
from mediamix.optimize import InfeasibleError, allocate, round_to_dollars

AWARENESS = ("ctv", "tiktok")


def scenario(
    bundle: dict,
    round_idx: int,
    budget_mult: float = 1.0,
    margin: Optional[float] = None,
    min_share: Optional[Dict[str, float]] = None,
    max_share: Optional[Dict[str, float]] = None,
    use_caps: bool = False,
) -> dict:
    meta, rnd = bundle["meta"], bundle["rounds"][round_idx]
    chans = meta["channels"]
    B = meta["budget_weekly"] * budget_mult
    margin = meta["margin"] if margin is None else margin
    min_share, max_share = min_share or {}, max_share or {}
    params = {c: ChannelParams(**rnd["fit"][c]) for c in chans}
    lo, hi = {}, {}
    for c in chans:
        floor = meta["awareness_floor_share"] if c in AWARENESS else 0.0
        lo[c] = max(floor, min_share.get(c, 0.0)) * B
        hi[c] = max_share.get(c, 1.0) * B
        if use_caps and round_idx > 0:
            base = bundle["rounds"][round_idx - 1]["allocation"][c] * budget_mult  # caps scale with the budget
            cap = rnd["caps"][c]
            lo[c], hi[c] = max(lo[c], base * (1 - cap)), min(hi[c], base * (1 + cap))
    try:
        a = allocate(params, B, lo, hi, margin=margin)
    except (InfeasibleError, ValueError) as e:
        why = " (round 2 also limits each channel to its shift cap from the last cycle)" if use_caps and round_idx > 0 else ""
        return {"ok": False, "error": f"{e}{why}"}
    even = {c: B / len(chans) for c in chans}
    even_rev = sum(steady_response(even[c], params[c]) for c in chans)
    profit_even = margin * even_rev - B
    return {
        "ok": True,
        "alloc": round_to_dollars(a.x, int(round(B))),
        "revenue": a.revenue,
        "even_revenue": even_rev,
        "lift_pct": 100.0 * (a.revenue / even_rev - 1.0),
        "profit": a.profit,
        "profit_even": profit_even,
        "profit_lift_pct": 100.0 * (a.profit - profit_even) / abs(profit_even) if profit_even else None,
        "saturated": a.saturated,
        "marginal_roi": a.marginal_roi,
        "lam": a.lam,
        "budget": B,
        "margin": margin,
    }


def parse_brief(text: str) -> dict:
    m = re.search(r"\$\s?([\d,.]+)\s*([kKmM])?", text)
    budget = None
    if m:
        try:
            budget = float(m.group(1).replace(",", ""))
            budget *= {"k": 1e3, "m": 1e6}.get((m.group(2) or "").lower(), 1)
        except ValueError:
            budget = None
    g = re.search(r"(\d{1,3}(?:\.\d+)?)\s*%\s*(?:gross\s*)?margin", text, re.I)
    return {
        "budget": budget,
        "margin": float(g.group(1)) / 100 if g else None,
        "awareness": bool(re.search(r"awareness", text, re.I)),
        "sales": bool(re.search(r"sales|revenue|conversion", text, re.I)),
    }
