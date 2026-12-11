"""Render web/bundle.json as the Oasis workspace skill the agents quote from."""
from __future__ import annotations

from typing import Optional

LABEL = {"search": "Search", "meta": "Meta", "tiktok": "TikTok", "ctv": "CTV", "retail": "Retail media"}


def _x(v: Optional[float]) -> str:
    return "n/a" if v is None else f"{v:.2f}x"


def render_engine_bundle(bundle: dict) -> str:
    m = bundle["meta"]
    out = [
        "---",
        "name: engine-bundle",
        "description: Numbers from the deterministic media-mix engine (synthetic data). Quote only these.",
        "---",
        "# Engine bundle",
        "",
        f"Synthetic data with known ground truth. Weekly budget ${m['budget_weekly']:,} over {m['flight_weeks']} weeks "
        f"(${m['budget_weekly'] * m['flight_weeks']:,} total). Gross margin {m['margin']:.2f} "
        f"(break-even marginal ROI {1 / m['margin']:.2f}x). CTV and TikTok carry a "
        f"{m['awareness_floor_share']:.0%} awareness floor.",
        "",
        "Rule: never state a number that is not in this file. If asked for one that is missing, say the engine has not produced it.",
        "",
    ]
    for r in bundle["rounds"]:
        out += [f"## Round {r['round']}", "",
                f"Headline: reallocating at the same spend lifts projected channel revenue {r['lift_pct']:+.1f}% vs an even split "
                f"({r['lift_pct_total']:+.1f}% of total revenue incl. organic); profit {r['profit_lift_pct']:+.1f}%. "
                f"Saturated: {'yes' if r['saturated'] else 'no'}.", "",
                "| Channel | Even/wk | Plan/wk | Marginal ROI at even | Platform ROAS | Incremental ROI | Over-credit |",
                "|---|---|---|---|---|---|---|"]
        for c in m["channels"]:
            ratio = r["overcredit_ratio"][c]
            out.append(f"| {LABEL[c]} | ${r['even_allocation'][c]:,} | ${r['allocation'][c]:,} | {_x(r['marginal_roi_even'][c])} | "
                       f"{_x(r['platform_roas'][c])} | {_x(r['incremental_roi'][c])} | "
                       f"{'n/a' if ratio is None else f'{ratio:.1f}x'} |")
        out.append("")
        if r["caps"]:
            out.append("Per-channel shift caps this cycle: " + ", ".join(f"{LABEL[c]} {v:.0%}" for c, v in r["caps"].items()) + ".")
        else:
            out.append("Round 1 is a new launch: no shift caps.")
        if r["geo_test_channels"]:
            out.append("Wide uncertainty, recommend a geo holdout test before larger moves: "
                       + ", ".join(f"{LABEL[c]} ({c})" for c in r["geo_test_channels"]) + ".")
        out.append("")
    e = bundle["eval"]
    rob = e["robustness"]
    errs = sorted(v["sat_spend_rel_err"] for k, v in e["recovery"].items() if not k.startswith("_"))
    sat_err = errs[len(errs) // 2]
    out += ["## How good is the model", "",
            f"Holdout forecast error {e['holdout']['model']:.1%} vs naive {e['holdout']['naive']:.1%}. "
            f"Across {rob['n']} simulated brands the optimizer beat the even split in {rob['wins_vs_even']}/{rob['n']} "
            f"(median {rob['median_lift_pct']:+.1f}%). Paid contribution is over-credited about "
            f"{(e['paid_credit_ratio'] - 1):.0%} because organic share is not identified. Saturation points are not reliably "
            "identified (median error " + f"{sat_err:.0%}" + "), so no saturation figures are given. Over-credit ratios are noisy "
            "estimates and can be wrong for individual channels; only the ranking of the worst channel is reliable. "
            "Real-world validation needs geo holdout tests.", ""]
    return "\n".join(out)
