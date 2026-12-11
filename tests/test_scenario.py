import json
from pathlib import Path

import pytest

from mediamix.scenario import parse_brief, scenario

BUNDLE = json.loads((Path(__file__).resolve().parent.parent / "web" / "bundle.json").read_text())
CH = BUNDLE["meta"]["channels"]


def test_default_scenario_reproduces_bundle_round_one():
    s = scenario(BUNDLE, 0)
    assert s["ok"] is True
    assert s["lift_pct"] == pytest.approx(BUNDLE["rounds"][0]["lift_pct"], abs=0.1)
    for c in CH:
        assert abs(s["alloc"][c] - BUNDLE["rounds"][0]["allocation"][c]) <= 2
    assert sum(s["alloc"].values()) == 18750


def test_round_two_stays_within_scaled_caps_across_budgets():
    for mult in (0.5, 1.5):
        s = scenario(BUNDLE, 1, budget_mult=mult, use_caps=True)
        assert s["ok"], s
        for c in CH:
            base = BUNDLE["rounds"][0]["allocation"][c] * mult
            assert abs(s["alloc"][c] - base) <= BUNDLE["rounds"][1]["caps"][c] * base + 1


def test_infeasible_locks_in_round_two_mention_shift_caps():
    s = scenario(BUNDLE, 1, use_caps=True, min_share={"meta": 0.6, "ctv": 0.6})
    assert s["ok"] is False and "shift cap" in s["error"].lower()


def test_min_above_max_is_infeasible():
    s = scenario(BUNDLE, 0, min_share={"search": 0.5}, max_share={"search": 0.3})
    assert s["ok"] is False and "search" in s["error"]


def test_margin_changes_saturated_flag():
    assert scenario(BUNDLE, 0, margin=0.2)["saturated"] is True
    assert scenario(BUNDLE, 0, margin=1.0)["saturated"] is False


def test_parse_brief():
    a = parse_brief("Q1 launch, $150K, DTC skincare, awareness + sales, US. 70% gross margin.")
    assert a == {"budget": 150000.0, "margin": 0.7, "awareness": True, "sales": True}
    b = parse_brief("Plan a launch for skincare")
    assert b["budget"] is None and b["margin"] is None
    assert parse_brief("budget $1.2M")["budget"] == 1_200_000.0
