"""Write tests/fixtures/optimizer_cases.json: Python optimizer results the JS port must match.

Run from repo root: .venv/bin/python scripts/make_fixtures.py  (needs web/bundle.json)
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mediamix.curves import ChannelParams  # noqa: E402
from mediamix.optimize import allocate, bounds_from  # noqa: E402
from mediamix.simulate import CHANNELS  # noqa: E402

bundle = json.loads((ROOT / "web" / "bundle.json").read_text())
FIT = bundle["rounds"][0]["fit"]
PARAMS = {c: ChannelParams(FIT[c]["vmax"], FIT[c]["k"], FIT[c]["s"], FIT[c]["theta"]) for c in CHANNELS}
B = 18750.0


def case(name, budget, margin=0.65, **bounds_kw):
    lo, hi = bounds_from(CHANNELS, budget, **bounds_kw)
    a = allocate(PARAMS, budget, lo, hi, margin=margin)
    return {"name": name, "params": FIT, "budget": budget, "lo": lo, "hi": hi, "margin": margin,
            "expect": {"x": a.x, "lam": a.lam, "revenue": a.revenue, "profit": a.profit,
                       "saturated": a.saturated}}


even = {c: B / 5 for c in CHANNELS}
cases = [
    case("budget_0.5x", B * 0.5),
    case("budget_1x", B),
    case("budget_1.5x", B * 1.5),
    case("awareness_floors", B, floor_share={"ctv": 0.10, "tiktok": 0.10}),
    case("meta_lock_min_40pct", B, floor_share={"meta": 0.40}),
    case("max_share_limits", B, max_share={"ctv": 0.25, "meta": 0.25}),
    case("round2_caps", B, baseline=even, cap_pct={c: 0.2 for c in CHANNELS}),
    case("saturated_budget", 5_000_000.0),
    case("margin_1.0", B, margin=1.0),
]
infeasible = [
    {"name": "floors_exceed_budget", "params": FIT, "budget": B, "margin": 0.65,
     "lo": {c: 0.3 * B for c in CHANNELS}, "hi": {c: B for c in CHANNELS}},
    {"name": "caps_below_budget", "params": FIT, "budget": B, "margin": 0.65,
     "lo": {c: 0.0 for c in CHANNELS}, "hi": {c: 1000.0 for c in CHANNELS}},
    {"name": "one_channel_min_above_max", "params": FIT, "budget": B, "margin": 0.65,
     "lo": {**{c: 0.0 for c in CHANNELS}, "search": 5000.0}, "hi": {**{c: B for c in CHANNELS}, "search": 3000.0}},
]
out = ROOT / "tests" / "fixtures" / "optimizer_cases.json"
out.write_text(json.dumps({"channels": CHANNELS, "cases": cases, "infeasible": infeasible}, indent=1))
print(f"wrote {out} ({len(cases)} cases)")
