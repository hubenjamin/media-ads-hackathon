"""One demo session: runs the agents, enforces the human approval gate, publishes events."""
from __future__ import annotations

import threading
import time
from typing import Any, Dict, List

from mediamix.agents.agents import run_analyst, run_planner
from mediamix.agents.llm import LLMUnavailable
from mediamix.agents.negotiation import CTV, negotiate
from mediamix.agents.tools import EngineTools


class EventBus:
    def __init__(self):
        self._events: List[dict] = []
        self._cv = threading.Condition()

    def emit(self, event: dict) -> None:
        with self._cv:
            self._events.append({"id": len(self._events), "t": round(time.time(), 2), **event})
            self._cv.notify_all()

    def snapshot(self, since: int = 0) -> List[dict]:
        with self._cv:
            return list(self._events[since:])

    def wait(self, since: int, timeout: float = 15.0) -> bool:
        with self._cv:
            return self._cv.wait_for(lambda: len(self._events) > since, timeout)

    def clear(self) -> None:
        with self._cv:
            self._events.clear()
            self._cv.notify_all()


class DemoSession:
    def __init__(self, llm, bundle: dict, bus: EventBus):
        self.llm, self.bundle, self.bus = llm, bundle, bus
        self.tools = EngineTools(bundle)
        self.stage = "idle"  # idle | running | awaiting_approval | approved | advanced
        self._lock = threading.Lock()
        self._planned = False

    # -- helpers ---------------------------------------------------------------
    def _guard(self, fn, *args) -> None:
        try:
            fn(*args)
        except LLMUnavailable as e:
            self.bus.emit({"type": "error", "message": f"No live response and no recording to replay ({e})."})
            self._reset_stage()
        except Exception as e:  # never leak a stack trace to the page
            self.bus.emit({"type": "error", "message": f"{type(e).__name__}: {str(e)[:200]}"})
            self._reset_stage()

    def _reset_stage(self) -> None:
        with self._lock:
            if self.stage == "running":
                self.stage = "approved" if self._planned else "idle"

    def _run(self, fn, background: bool, *args) -> None:
        if background:
            threading.Thread(target=self._guard, args=(fn, *args), daemon=True).start()
        else:
            self._guard(fn, *args)

    def reset(self) -> None:
        with self._lock:
            self.stage, self._planned = "idle", False
        self.bus.clear()

    # -- public ------------------------------------------------------------------
    def start(self, brief: str, background: bool = True) -> bool:
        with self._lock:
            if self.stage == "running":
                return False
            self.stage = "running"
        self._run(self._do_start, background, brief)
        return True

    def approve(self) -> bool:
        with self._lock:
            if self.stage != "awaiting_approval":
                return False
            self.stage = "approved"
        self.bus.emit({"type": "approved", "message": "Approved by a human. IO and confirmation email would be sent now (simulated; nothing leaves this machine)."})
        return True

    def advance(self, background: bool = True) -> bool:
        with self._lock:
            if not self._planned:
                ok = False
            elif self.stage in ("running", "advanced"):
                ok = False
            else:
                ok, self.stage = True, "running"
        if not ok:
            self.bus.emit({"type": "error", "message": "Run the plan first (and wait for it to finish) before advancing two weeks."})
            return False
        self.bus.emit({"type": "advance"})
        self._run(self._do_advance, background)
        return True

    # -- phases --------------------------------------------------------------------
    def _do_start(self, brief: str) -> None:
        emit = self.bus.emit
        emit({"type": "stage", "name": "planning"})
        plan = run_planner(self.llm, self.tools, brief, emit)
        emit({"type": "agent_message", "agent": "planner", "text": plan["text"], "replayed": plan["replayed"]})
        if plan["needs_clarification"] or plan["out_of_range"]:
            with self._lock:
                self.stage = "idle"
            return
        args = plan["scenario_args"]
        emit({"type": "set_controls", "budget_multiplier": args["budget_multiplier"], "margin": args["margin"]})
        self._planned = True

        emit({"type": "stage", "name": "negotiating"})
        ctv_weekly = self.bundle["rounds"][0]["allocation"]["ctv"] * args["budget_multiplier"]
        deal = negotiate(self.llm, CTV, ctv_weekly, self.bundle["meta"]["flight_weeks"], emit)
        emit({"type": "deal", "status": deal.status, "cpm": deal.cpm, "ask": CTV.ask, "floor": CTV.floor,
              "walk_away": CTV.walk_away, "extra_impressions_pct": deal.extra_impressions_pct, "item": CTV.item})
        if deal.status != "deal":
            with self._lock:
                self.stage = "approved"  # nothing to approve; plan is still advanceable
            emit({"type": "agent_message", "agent": "buyer", "text": "No deal inside our walk-away. We will keep CTV on the programmatic path.", "replayed": False})
            return
        with self._lock:
            self.stage = "awaiting_approval"
        emit({"type": "approval_request", "item": CTV.item, "cpm": deal.cpm,
              "message": f"Approve the {CTV.item} insertion order at ${deal.cpm:.2f} CPM?"})

    def _do_advance(self) -> None:
        emit = self.bus.emit
        emit({"type": "stage", "name": "checkpoint"})
        res = run_analyst(self.llm, self.tools, emit)
        emit({"type": "agent_message", "agent": "analyst", "text": res["text"], "replayed": res["replayed"]})
        with self._lock:
            self.stage = "advanced"
