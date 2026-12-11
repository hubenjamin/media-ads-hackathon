import json

import pytest

from mediamix.agents.llm import LLMResult
from mediamix.agents.negotiation import CTV, negotiate


class Scripted:
    """Stands in for LLM: returns queued strings per role."""

    def __init__(self, buyer=(), seller=()):
        self.q = {"buyer": list(buyer), "seller": list(seller)}
        self.calls = []

    def complete(self, role, system, user, **kw):
        self.calls.append(role)
        return LLMResult(text=self.q[role].pop(0))


def js(cpm, msg="m", accept=False):
    return json.dumps({"cpm": cpm, "message": msg, "accept": accept})


def run(buyer, seller, **kw):
    events = []
    deal = negotiate(Scripted(buyer, seller), CTV, 6000.0, 8, events.append, **kw)
    return deal, events


def test_reaches_deal_between_floor_and_walk_away():
    deal, ev = run([js(11.2), js(12.0)], [js(12.8), js(12.0, accept=True)])
    assert deal.status == "deal" and deal.cpm == 12.0
    assert CTV.floor <= deal.cpm <= CTV.walk_away
    assert [e["speaker"] for e in ev if e["type"] == "negotiation_turn"] == ["buyer", "seller", "buyer", "seller"]


def test_seller_below_floor_is_clamped_and_flagged():
    deal, ev = run([js(11.2), js(10.5, accept=True)], [js(9.0, "ok, 9")], max_turns=1)
    seller_turn = [e for e in ev if e.get("speaker") == "seller"][0]
    assert seller_turn["cpm"] == CTV.floor and seller_turn["clamped"] is True


def test_buyer_above_walk_away_is_clamped():
    deal, ev = run([js(13.5)], [js(13.0)], max_turns=1)
    buyer_turn = [e for e in ev if e.get("speaker") == "buyer"][0]
    assert buyer_turn["cpm"] == CTV.walk_away and buyer_turn["clamped"] is True


def test_buyer_accepting_a_counter_above_walk_away_is_not_a_deal():
    deal, _ = run([js(11.2), js(12.5, accept=True)], [js(13.5), js(13.0)], max_turns=2)
    assert deal.status == "no_deal" or deal.cpm <= CTV.walk_away


def test_garbage_output_is_retried_then_scripted():
    deal, ev = run(["not json", "still not json", js(12.0, accept=True)], [js(12.0, accept=True)], max_turns=2)
    turns = [e for e in ev if e["type"] == "negotiation_turn"]
    assert all(CTV.floor <= t["cpm"] <= max(CTV.ask, CTV.walk_away) for t in turns)
    assert turns[0]["speaker"] == "buyer" and turns[0]["fallback"] is True


def test_no_deal_when_exchanges_run_out():
    deal, _ = run([js(11.0)] * 4, [js(13.0)] * 4)
    assert deal.status == "no_deal" and deal.cpm is None and deal.extra_impressions_pct is None


def test_extra_impressions_pct_is_ask_over_deal():
    deal, _ = run([js(12.0)], [js(12.0, accept=True)])
    assert deal.extra_impressions_pct == pytest.approx(round((14.0 / 12.0 - 1) * 100, 1))


def test_buyer_gets_a_closing_turn_when_final_counter_is_within_walk_away():
    deal, ev = run([js(11.2), js(12.4, accept=True)], [js(12.4)], max_turns=1)
    assert deal.status == "deal" and deal.cpm == 12.4
    assert ev[-1]["speaker"] == "buyer" and ev[-1]["accepted"] is True


def test_closing_decline_is_no_deal():
    deal, _ = run([js(11.2), js(11.5, accept=False)], [js(12.4)], max_turns=1)
    assert deal.status == "no_deal"


def test_no_closing_turn_when_final_counter_is_above_walk_away():
    llm = Scripted([js(11.0)], [js(13.0)])
    deal = negotiate(llm, CTV, 6000.0, 8, lambda e: None, max_turns=1)
    assert deal.status == "no_deal" and llm.calls.count("buyer") == 1


def test_agents_are_told_how_many_exchanges_remain():
    seen = []

    class Spy(Scripted):
        def complete(self, role, system, user, **kw):
            seen.append(user)
            return super().complete(role, system, user, **kw)

    negotiate(Spy([js(11.0)], [js(13.0)]), CTV, 6000.0, 8, lambda e: None, max_turns=1)
    assert "exchange 1 of 1" in seen[0].lower()
