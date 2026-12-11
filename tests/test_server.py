import json
import threading
import time
import urllib.request
from pathlib import Path

import pytest

from mediamix.agents.llm import LLMResult, LLMUnavailable
from mediamix.agents.server import make_server
from mediamix.agents.session import DemoSession, EventBus

ROOT = Path(__file__).resolve().parent.parent
BUNDLE = json.loads((ROOT / "web" / "bundle.json").read_text())
BRIEF = "Q1 launch, $150K, DTC skincare, awareness + sales, US"


def offer(cpm, accept=False):
    return json.dumps({"cpm": cpm, "message": f"offer {cpm}", "accept": accept})


class ScriptedLLM:
    def __init__(self, replayed=False, fail=None):
        self.q = {"buyer": [offer(11.2), offer(12.0)], "seller": [offer(12.8), offer(12.0, True)]}
        self.replayed, self.fail = replayed, fail

    def complete(self, role, system, user, **kw):
        if self.fail:
            raise self.fail
        if role in self.q:
            return LLMResult(self.q[role].pop(0), replayed=self.replayed)
        return LLMResult(f"{role} says hello", replayed=self.replayed)


@pytest.fixture()
def app():
    bus = EventBus()
    session = DemoSession(ScriptedLLM(), BUNDLE, bus)
    srv = make_server(session, ROOT / "web", "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{srv.server_address[1]}"
    yield session, bus, base
    srv.shutdown()


def post(base, path, body=None):
    req = urllib.request.Request(base + path, data=json.dumps(body or {}).encode(), method="POST",
                                 headers={"Content-Type": "application/json"})
    return json.loads(urllib.request.urlopen(req, timeout=5).read())


def wait_for(bus, type_, timeout=5):
    end = time.time() + timeout
    while time.time() < end:
        if any(e["type"] == type_ for e in bus.snapshot(0)):
            return
        time.sleep(0.02)
    raise AssertionError(f"no {type_} event; got {[e['type'] for e in bus.snapshot(0)]}")


def test_start_runs_planner_then_negotiation_then_waits_for_approval(app):
    _, bus, base = app
    post(base, "/api/start", {"brief": BRIEF})
    wait_for(bus, "approval_request")
    types = [e["type"] for e in bus.snapshot(0)]
    assert types.index("agent_message") < types.index("negotiation_turn") < types.index("deal") < types.index("approval_request")
    assert "approved" not in types
    assert [e for e in bus.snapshot(0) if e["type"] == "agent_message"][0]["agent"] == "planner"


def test_approve_is_idempotent_and_only_after_request(app):
    session, bus, base = app
    assert post(base, "/api/approve")["ok"] is False  # before any request
    post(base, "/api/start", {"brief": BRIEF})
    wait_for(bus, "approval_request")
    assert post(base, "/api/approve")["ok"] is True
    assert post(base, "/api/approve")["ok"] is False
    assert [e["type"] for e in bus.snapshot(0)].count("approved") == 1


def test_advance_before_plan_is_an_error_event(app):
    _, bus, base = app
    assert post(base, "/api/advance")["ok"] is False
    assert any(e["type"] == "error" for e in bus.snapshot(0))


def test_advance_after_plan_runs_analyst(app):
    _, bus, base = app
    post(base, "/api/start", {"brief": BRIEF})
    wait_for(bus, "approval_request")
    post(base, "/api/approve")
    assert post(base, "/api/advance")["ok"] is True
    wait_for(bus, "advance")
    end = time.time() + 5
    while time.time() < end and not any(e.get("agent") == "analyst" for e in bus.snapshot(0)):
        time.sleep(0.02)
    assert any(e.get("agent") == "analyst" for e in bus.snapshot(0))


def test_replayed_flag_reaches_events():
    bus = EventBus()
    DemoSession(ScriptedLLM(replayed=True), BUNDLE, bus).start(BRIEF, background=False)
    assert all(e["replayed"] for e in bus.snapshot(0) if e["type"] in ("agent_message", "negotiation_turn"))


def test_llm_failure_becomes_error_event_and_server_survives(app):
    session, bus, base = app
    session.llm = ScriptedLLM(fail=LLMUnavailable("no recording for role 'planner'"))
    post(base, "/api/start", {"brief": BRIEF})
    wait_for(bus, "error")
    assert json.loads(urllib.request.urlopen(base + "/api/status", timeout=5).read())["available"] is True


def test_no_budget_brief_stops_after_one_question(app):
    _, bus, base = app
    post(base, "/api/start", {"brief": "Plan a launch for skincare"})
    time.sleep(0.4)
    types = [e["type"] for e in bus.snapshot(0)]
    assert "negotiation_turn" not in types and "approval_request" not in types
    assert "agent_message" in types


def test_sse_stream_sends_data_lines(app):
    _, bus, base = app
    bus.emit({"type": "stage", "name": "hello"})
    resp = urllib.request.urlopen(base + "/api/events?since=0", timeout=5)
    line = resp.readline().decode()
    assert line.startswith("data: ") and json.loads(line[6:])["name"] == "hello"


def test_static_files_served_and_traversal_blocked(app):
    _, _, base = app
    assert b"Agents Buy Media" in urllib.request.urlopen(base + "/", timeout=5).read()
    with pytest.raises(urllib.error.HTTPError):
        urllib.request.urlopen(base + "/../pyproject.toml", timeout=5)
