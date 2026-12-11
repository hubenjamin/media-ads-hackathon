import json
from pathlib import Path

from mediamix.agents.agents import run_analyst, run_planner
from mediamix.agents.llm import LLMResult
from mediamix.agents.tools import EngineTools

BUNDLE = json.loads((Path(__file__).resolve().parent.parent / "web" / "bundle.json").read_text())
TOOLS = EngineTools(BUNDLE)


class FakeLLM:
    def __init__(self, text="reply", call_tool=None):
        self.text, self.call_tool, self.calls = text, call_tool, []

    def complete(self, role, system, user, tools=None, handler=None, max_tokens=4000):
        self.calls.append({"role": role, "system": system, "user": user, "tools": tools})
        calls = []
        if self.call_tool and handler:
            name, args = self.call_tool
            calls.append({"name": name, "input": args, "result": handler(name, args)})
        return LLMResult(text=self.text, tool_calls=calls)


def test_no_budget_asks_one_question_with_no_tools():
    llm, ev = FakeLLM("What is the budget?"), []
    r = run_planner(llm, TOOLS, "Plan a launch for skincare", ev.append)
    assert r["needs_clarification"] is True
    assert not llm.calls[0]["tools"]
    assert "exactly one" in llm.calls[0]["system"].lower()


def test_out_of_range_budget_gets_range_message_without_calling_the_llm():
    llm = FakeLLM()
    r = run_planner(llm, TOOLS, "Launch, $500K, DTC skincare", [].append)
    assert r["out_of_range"] is True and llm.calls == [] and "$75,000" in r["text"]


def test_normal_brief_gets_tools_rules_and_emits_tool_calls():
    llm, ev = FakeLLM("plan", call_tool=("get_plan", {"round": 1})), []
    r = run_planner(llm, TOOLS, "Q1 launch, $150K, DTC skincare, awareness + sales, US", ev.append)
    assert {t["name"] for t in llm.calls[0]["tools"]} == {"get_plan", "run_scenario", "truth_check", "model_quality"}
    assert "never compute" in llm.calls[0]["system"].lower()
    assert "assuming 65%" in llm.calls[0]["user"]
    assert any(e["type"] == "tool_call" and e["name"] == "get_plan" for e in ev)
    assert r["scenario_args"] == {"budget_multiplier": 1.0, "margin": None}


def test_margin_from_the_brief_is_used_and_not_assumed():
    llm = FakeLLM()
    r = run_planner(llm, TOOLS, "Launch $150K skincare, 70% gross margin", [].append)
    assert r["scenario_args"]["margin"] == 0.7
    assert "assuming" not in llm.calls[0]["user"].lower()


def test_analyst_gets_tools_and_never_compute_rule():
    llm, ev = FakeLLM("analysis", call_tool=("truth_check", {"round": 2})), []
    r = run_analyst(llm, TOOLS, ev.append)
    assert r["text"] == "analysis" and llm.calls[0]["tools"]
    assert "never compute" in llm.calls[0]["system"].lower()
    assert any(e["type"] == "tool_call" and e["agent"] == "analyst" for e in ev)


def test_replayed_tool_calls_are_still_shown_as_events():
    class Replay:
        def complete(self, role, system, user, **kw):
            return LLMResult("recorded", tool_calls=[{"name": "get_plan", "input": {"round": 1}, "result": "{}"}], replayed=True)

    ev = []
    run_planner(Replay(), TOOLS, "Q1 launch, $150K, DTC skincare", ev.append)
    assert [e["name"] for e in ev if e["type"] == "tool_call"] == ["get_plan"]
    ev2 = []
    run_analyst(Replay(), TOOLS, ev2.append)
    assert any(e["type"] == "tool_call" and e["agent"] == "analyst" for e in ev2)
