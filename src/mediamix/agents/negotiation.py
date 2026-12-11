"""Buyer vs Seller negotiation. Agents choose offers and words; code enforces the limits."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional


@dataclass(frozen=True)
class RateCard:
    item: str
    ask: float
    floor: float
    target: float
    walk_away: float


CTV = RateCard("CTV (premium streaming)", ask=14.00, floor=10.50, target=11.20, walk_away=12.50)


@dataclass
class Deal:
    status: str  # "deal" | "no_deal"
    cpm: Optional[float]
    turns: List[dict] = field(default_factory=list)
    extra_impressions_pct: Optional[float] = None


BUYER_SYSTEM = (
    "You are the Buyer in a media negotiation. Your target CPM is ${target:.2f} and you must never agree to more than ${walk:.2f}. "
    "Open near your target, concede in small steps, ask for added value (make-goods, extra impressions) before price, and accept a counter only if it is at or below your walk-away. "
    "Keep messages to two sentences."
)
SELLER_SYSTEM = (
    "You are the Seller (a publisher sales rep). Your ask is ${ask:.2f} CPM and you must never go below ${floor:.2f}. "
    "Concede in small steps toward the Buyer, you may trade price for value (make-goods, extra impressions), and accept a Buyer offer only if it is at or above your floor. "
    "Keep messages to two sentences."
)
REPLY_FORMAT = 'Reply with ONLY a JSON object: {"cpm": <number>, "message": "<what you say>", "accept": <true|false>}. "accept": true means you accept the other side\'s latest offer.'


def _parse(text: str) -> Optional[dict]:
    i = text.find("{")
    if i < 0:
        return None
    try:
        obj, _ = json.JSONDecoder().raw_decode(text[i:])
        float(obj["cpm"])
        return {"cpm": float(obj["cpm"]), "message": str(obj.get("message", "")), "accept": bool(obj.get("accept", False))}
    except (ValueError, KeyError, TypeError):
        return None


def _mid(a: float, b: float) -> float:
    return round((a + b) / 2, 2)


def _scripted(role: str, card: RateCard, last_buyer, last_seller) -> dict:
    if role == "buyer":
        if last_buyer is None:
            return {"cpm": card.target, "message": f"We can do ${card.target:.2f} CPM for this flight.", "accept": False}
        if last_seller is not None and last_seller <= card.walk_away:
            return {"cpm": last_seller, "message": "That works for us.", "accept": True}
        return {"cpm": _mid(last_buyer, card.walk_away), "message": "We can move a little on price.", "accept": False}
    if last_seller is None:
        return {"cpm": card.ask, "message": f"Our rate is ${card.ask:.2f} CPM.", "accept": False}
    if last_buyer is not None and last_buyer >= max(card.floor, last_seller * 0.9):
        return {"cpm": last_buyer, "message": "Deal.", "accept": True}
    return {"cpm": max(card.floor, _mid(last_seller, card.floor)), "message": "We can meet you partway.", "accept": False}


def negotiate(llm, card: RateCard, weekly_spend: float, flight_weeks: int, emit: Callable[[dict], None],
              max_turns: int = 4) -> Deal:
    turns: List[dict] = []
    last_buyer: Optional[float] = None
    last_seller: Optional[float] = None
    systems = {"buyer": BUYER_SYSTEM.format(target=card.target, walk=card.walk_away),
               "seller": SELLER_SYSTEM.format(ask=card.ask, floor=card.floor)}

    def speak(role: str, n: int = 0, closing: bool = False) -> dict:
        transcript = "\n".join(f"{t['speaker'].title()}: ${t['cpm']:.2f} CPM. \"{t['message']}\"" for t in turns) or "(no offers yet)"
        if closing:
            move = (f"Final answer. The Seller's last counter is ${last_seller:.2f} CPM, within your walk-away of ${card.walk_away:.2f}. "
                    'Reply accept true to take it, or accept false to walk away. ' + REPLY_FORMAT)
        else:
            move = (f"Exchange {n} of {max_turns}. The negotiation ends after exchange {max_turns}, so converge on a number you can both live with. "
                    f"Your move. {REPLY_FORMAT}")
        context = (f"Line item: {card.item}. Flight: {flight_weeks} weeks, about ${weekly_spend * flight_weeks:,.0f} total spend.\n"
                   f"Conversation so far:\n{transcript}\n\n{move}")
        res, parsed = None, None
        for attempt in range(2):
            res = llm.complete(role, systems[role], context + ("" if attempt == 0 else "\n\nYour last reply was not valid JSON. Reply with only the JSON object."), max_tokens=600)
            parsed = _parse(res.text)
            if parsed:
                break
        fallback = parsed is None
        if fallback:
            parsed = _scripted(role, card, last_buyer, last_seller)
        parsed["fallback"], parsed["replayed"] = fallback, bool(getattr(res, "replayed", False))
        return parsed

    def record(role: str, p: dict, cpm: float, clamped: bool, accepted: bool) -> None:
        turn = {"type": "negotiation_turn", "speaker": role, "cpm": round(cpm, 2), "message": p["message"],
                "clamped": clamped, "fallback": p["fallback"], "replayed": p["replayed"], "accepted": accepted}
        turns.append(turn)
        emit(turn)

    def finish(cpm: float) -> Deal:
        return Deal("deal", round(cpm, 2), turns, round((card.ask / cpm - 1) * 100, 1))

    for n in range(1, max_turns + 1):
        b = speak("buyer", n)
        if b["accept"] and last_seller is not None and last_seller <= card.walk_away:
            record("buyer", b, last_seller, False, True)
            return finish(last_seller)
        cpm = min(b["cpm"], card.walk_away)
        record("buyer", b, cpm, cpm != b["cpm"] or b["accept"], False)
        last_buyer = cpm

        s = speak("seller", n)
        if s["accept"] and last_buyer >= card.floor:
            record("seller", s, last_buyer, False, True)
            return finish(last_buyer)
        cpm = max(s["cpm"], card.floor)
        record("seller", s, cpm, cpm != s["cpm"] or s["accept"], False)
        last_seller = cpm
    if last_seller is not None and card.floor <= last_seller <= card.walk_away:
        b = speak("buyer", closing=True)  # the Buyer always gets to answer a counter that is inside its walk-away
        if b["accept"]:
            record("buyer", b, last_seller, False, True)
            return finish(last_seller)
        record("buyer", b, min(b["cpm"], card.walk_away), min(b["cpm"], card.walk_away) != b["cpm"], False)
    return Deal("no_deal", None, turns, None)
