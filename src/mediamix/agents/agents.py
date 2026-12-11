"""Planner and Analyst: Claude agents that explain engine results. They never compute numbers."""
from __future__ import annotations

import json
from typing import Callable

from mediamix.agents.tools import EngineTools
from mediamix.scenario import parse_brief

BASE_BUDGET = 150_000

PLANNER_SYSTEM = (
    "You are the Planner on a media-buying team. You turn one campaign brief into a cross-channel plan. "
    "You never compute numbers yourself: every dollar, percentage and ROI you state must come from an engine tool result. "
    "Use get_plan when the brief matches the default plan ($150,000, default margin); use run_scenario with the budget_multiplier and margin you are given otherwise. "
    "Reply with: a compact plan (weekly dollars per channel), the headline lift and profit lift, one sentence of rationale per notable channel, "
    "and a geo-holdout-test recommendation for channels the engine flags. Say the data is synthetic. Do not claim to beat Meta or Google inside their own platforms. "
    "Use plain text with short '-' bullet lines: no tables, no headings. Keep it under 180 words."
)
CLARIFY_SYSTEM = (
    "You are the Planner on a media-buying team. The brief has no budget. Ask exactly one short clarifying question about the budget and nothing else. "
    "Do not give a plan, numbers or options."
)
ANALYST_SYSTEM = (
    "You are the Analyst. Two weeks have passed and the model has been refit. You never compute numbers yourself: quote engine tool results only. "
    "Call get_plan for rounds 1 and 2 and truth_check for round 2. Explain, per channel, how weekly spend moved and confirm no channel exceeded its shift cap; "
    "name the channels flagged for a geo holdout test and the channels that look over-credited by their platform (directional only, the estimates are noisy). "
    "End with a one-line recommendation that waits for human approval. Use plain text with short '-' bullet lines: no tables, no headings. Keep it under 160 words."
)


def _handler(tools: EngineTools, agent: str, emit: Callable[[dict], None]):
    def run(name: str, args: dict) -> str:
        result = tools.call(name, args)
        emit({"type": "tool_call", "agent": agent, "name": name, "args": args,
              "summary": result.get("error") or ("ok" if result.get("ok", True) else result.get("error", "failed"))})
        return json.dumps(result)
    return run


def _show_replayed_tools(res, agent: str, emit: Callable[[dict], None]) -> None:
    """A replayed answer never ran the handler, so surface its recorded tool calls to the page."""
    if res.replayed:
        for c in res.tool_calls:
            emit({"type": "tool_call", "agent": agent, "name": c["name"], "args": c["input"], "summary": "ok"})


def run_planner(llm, tools: EngineTools, brief: str, emit: Callable[[dict], None]) -> dict:
    parsed = parse_brief(brief)
    out = {"text": "", "needs_clarification": False, "out_of_range": False, "scenario_args": None, "replayed": False}
    if parsed["budget"] is None:
        res = llm.complete("planner", CLARIFY_SYSTEM, f"Brief: {brief}", max_tokens=300)
        return {**out, "text": res.text, "needs_clarification": True, "replayed": res.replayed}
    mult = parsed["budget"] / BASE_BUDGET
    if not 0.5 <= mult <= 1.5:
        lo, hi = BASE_BUDGET * 0.5, BASE_BUDGET * 1.5
        return {**out, "out_of_range": True,
                "text": f"The demo engine covers budgets between ${lo:,.0f} and ${hi:,.0f}. Your ${parsed['budget']:,.0f} is outside that range."}
    margin = parsed["margin"]
    margin_line = (f"Gross margin: {margin:.0%} (stated in the brief)." if margin
                   else "Gross margin: not stated. Say \"assuming 65% gross margin\" in your reply.")
    user = (f"Brief: {brief}\nBudget multiplier vs the default $150,000 plan: {mult:.2f}\n{margin_line}\n"
            f"Awareness goal: {'yes (CTV and TikTok keep a 10% floor)' if parsed['awareness'] else 'no'}.")
    res = llm.complete("planner", PLANNER_SYSTEM, user, tools=tools.definitions(),
                       handler=_handler(tools, "planner", emit), max_tokens=1500)
    _show_replayed_tools(res, "planner", emit)
    return {**out, "text": res.text, "scenario_args": {"budget_multiplier": round(mult, 4), "margin": margin}, "replayed": res.replayed}


def run_analyst(llm, tools: EngineTools, emit: Callable[[dict], None]) -> dict:
    res = llm.complete("analyst", ANALYST_SYSTEM, "The two-week checkpoint has run. Explain what changed and recommend the shift.",
                       tools=tools.definitions(), handler=_handler(tools, "analyst", emit), max_tokens=1500)
    _show_replayed_tools(res, "analyst", emit)
    return {"text": res.text, "replayed": res.replayed}
