import json
from pathlib import Path

from mediamix.agents.tools import EngineTools

BUNDLE = json.loads((Path(__file__).resolve().parent.parent / "web" / "bundle.json").read_text())
T = EngineTools(BUNDLE)


def test_definitions_are_claude_tool_schemas():
    names = {d["name"] for d in T.definitions()}
    assert names == {"get_plan", "run_scenario", "truth_check", "model_quality"}
    assert all("input_schema" in d and d["description"] for d in T.definitions())


def test_get_plan_returns_engine_numbers():
    r = T.call("get_plan", {"round": 1})
    assert r["allocation"] == BUNDLE["rounds"][0]["allocation"]
    assert r["lift_pct"] == round(BUNDLE["rounds"][0]["lift_pct"], 1)


def test_run_scenario_and_validation():
    ok = T.call("run_scenario", {"round": 1, "budget_multiplier": 1.0})
    assert ok["ok"] is True and sum(ok["alloc"].values()) == 18750
    assert "error" in T.call("run_scenario", {"round": 1, "budget_multiplier": 3})
    assert "error" in T.call("get_plan", {"round": 7})
    assert "error" in T.call("nonexistent", {})


def test_truth_check_carries_ground_truth_and_caveat():
    r = T.call("truth_check", {"round": 1})
    assert r["channels"]["search"]["ground_truth_ratio"] is not None
    assert "wrong for individual channels" in r["caveat"]


def test_model_quality_states_saturation_not_met():
    r = T.call("model_quality", {})
    assert r["saturation_points_reliably_identified"] is False
    assert r["robustness"]["wins_vs_even"] <= r["robustness"]["n"]


def test_round_two_plan_reports_moves_and_cap_compliance():
    r = T.call("get_plan", {"round": 2})
    moves = r["change_vs_round_1"]
    assert set(moves) == set(BUNDLE["meta"]["channels"])
    assert all(m["within_cap"] for m in moves.values())
    m = moves["meta"]
    assert m["from"] == BUNDLE["rounds"][0]["allocation"]["meta"] and m["to"] == BUNDLE["rounds"][1]["allocation"]["meta"]
    assert m["cap_pct"] == BUNDLE["rounds"][1]["caps"]["meta"] * 100
    assert "change_vs_round_1" not in T.call("get_plan", {"round": 1})
