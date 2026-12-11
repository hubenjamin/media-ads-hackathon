"""Engine tools the agents may call. Everything numeric comes from here, never from the model."""
from __future__ import annotations

from typing import Any, Callable, Dict, List

from mediamix.scenario import scenario

_ROUND = {"type": "integer", "enum": [1, 2], "description": "1 = launch plan, 2 = after advancing two weeks"}
_SHARES = {"type": "object", "additionalProperties": {"type": "number"},
           "description": "channel -> share of weekly budget (0-1)"}


class EngineTools:
    def __init__(self, bundle: dict):
        self.b = bundle
        self.ch: List[str] = bundle["meta"]["channels"]
        self._fns: Dict[str, Callable[[dict], dict]] = {
            "get_plan": self._get_plan, "run_scenario": self._run_scenario,
            "truth_check": self._truth_check, "model_quality": self._model_quality,
        }

    def definitions(self) -> List[dict]:
        obj = lambda props, req=(): {"type": "object", "properties": props, "required": list(req)}
        return [
            {"name": "get_plan", "description": "The engine's channel plan for a round: weekly dollars per channel, even split, lift vs even split, profit lift, saturation flag, channels needing a geo test, shift caps.",
             "input_schema": obj({"round": _ROUND}, ["round"])},
            {"name": "run_scenario", "description": "What-if: re-run the optimizer with a different total budget (0.5-1.5 x), gross margin, or per-channel min/max budget shares. Returns weekly dollars per channel and lift.",
             "input_schema": obj({"round": _ROUND, "budget_multiplier": {"type": "number"}, "margin": {"type": "number"},
                                  "min_share": _SHARES, "max_share": _SHARES}, ["round"])},
            {"name": "truth_check", "description": "Platform-reported ROAS versus model-estimated incremental ROI per channel, with the synthetic ground-truth over-credit ratio.",
             "input_schema": obj({"round": _ROUND}, ["round"])},
            {"name": "model_quality", "description": "How good the model is on synthetic data: forecast error, win rate vs even split, and known limitations.",
             "input_schema": obj({})},
        ]

    def call(self, name: str, args: dict) -> dict:
        fn = self._fns.get(name)
        if not fn:
            return {"error": f"unknown tool '{name}'"}
        try:
            return fn(args or {})
        except Exception as e:  # bad arguments come back to the model as data
            return {"error": f"{type(e).__name__}: {e}"}

    # -- tools -------------------------------------------------------------
    def _round(self, args: dict) -> int:
        r = args.get("round")
        if r not in (1, 2):
            raise ValueError("round must be 1 or 2")
        return r - 1

    def _get_plan(self, args: dict) -> dict:
        i = self._round(args)
        r = self.b["rounds"][i]
        out = {"round": i + 1, "weekly_budget": self.b["meta"]["budget_weekly"], "flight_weeks": self.b["meta"]["flight_weeks"],
                "margin": self.b["meta"]["margin"], "allocation": r["allocation"], "even_allocation": r["even_allocation"],
                "lift_pct": round(r["lift_pct"], 1), "lift_pct_total_revenue": round(r["lift_pct_total"], 1),
                "profit_lift_pct": None if r["profit_lift_pct"] is None else round(r["profit_lift_pct"], 1),
                "saturated": r["saturated"], "geo_test_channels": r["geo_test_channels"], "shift_caps": r["caps"],
                "note": "lift_pct is on channel-attributable revenue (excludes organic baseline); data is synthetic"}
        if i > 0:
            prev = self.b["rounds"][i - 1]["allocation"]
            out["change_vs_round_1"] = {
                c: {"from": prev[c], "to": r["allocation"][c], "pct": round(100 * (r["allocation"][c] - prev[c]) / prev[c], 1),
                    "cap_pct": r["caps"][c] * 100, "within_cap": abs(r["allocation"][c] - prev[c]) <= r["caps"][c] * prev[c] + 1}
                for c in self.ch}
        return out

    def _run_scenario(self, args: dict) -> dict:
        i = self._round(args)
        mult = float(args.get("budget_multiplier", 1.0))
        if not 0.5 <= mult <= 1.5:
            raise ValueError("budget_multiplier must be between 0.5 and 1.5")
        margin = args.get("margin")
        if margin is not None and not 0 < float(margin) <= 1:
            raise ValueError("margin must be in (0, 1]")
        s = scenario(self.b, i, budget_mult=mult, margin=None if margin is None else float(margin),
                     min_share=args.get("min_share"), max_share=args.get("max_share"), use_caps=i > 0)
        if not s["ok"]:
            return {"ok": False, "error": s["error"]}
        return {"ok": True, "weekly_budget": round(s["budget"]), "alloc": s["alloc"], "lift_pct": round(s["lift_pct"], 1),
                "profit_lift_pct": None if s["profit_lift_pct"] is None else round(s["profit_lift_pct"], 1),
                "saturated": s["saturated"], "marginal_roi": {c: round(v, 2) for c, v in s["marginal_roi"].items()}}

    def _truth_check(self, args: dict) -> dict:
        r = self.b["rounds"][self._round(args)]
        f = lambda v: None if v is None else round(v, 2)
        return {"channels": {c: {"platform_roas": f(r["platform_roas"][c]), "incremental_roi": f(r["incremental_roi"][c]),
                                 "estimated_over_credit_ratio": f(r["overcredit_ratio"][c]),
                                 "ground_truth_ratio": f(r["true_overcredit_ratio"][c])} for c in self.ch},
                "caveat": "Estimated ratios are noisy on 52 weeks and can be wrong for individual channels; only the ranking of the worst channel is reliable."}

    def _model_quality(self, args: dict) -> dict:
        e = self.b["eval"]
        sat = sorted(v["sat_spend_rel_err"] for k, v in e["recovery"].items() if not k.startswith("_"))
        return {"holdout_forecast_error": round(e["holdout"]["model"], 3), "naive_forecast_error": round(e["holdout"]["naive"], 3),
                "robustness": {"n": e["robustness"]["n"], "wins_vs_even": e["robustness"]["wins_vs_even"],
                               "median_lift_pct": round(e["robustness"]["median_lift_pct"], 1), "worst_lift_pct": round(min(e["robustness"]["lifts_pct"]), 1)},
                "paid_credit_ratio": round(e["paid_credit_ratio"], 2),
                "saturation_points_reliably_identified": False, "median_saturation_error": round(sat[len(sat) // 2], 2),
                "note": "Synthetic data; the simulator was tuned by the team. Validation in the real world needs geo holdout tests."}
