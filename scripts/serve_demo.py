"""Run the live-agents demo: .venv/bin/python scripts/serve_demo.py [--port 8000] [--fake] [--no-fallback]"""
import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mediamix.agents.llm import LLMResult, llm_from_env  # noqa: E402
from mediamix.agents.server import make_server  # noqa: E402
from mediamix.agents.session import DemoSession, EventBus  # noqa: E402
from mediamix.agents.tools import EngineTools  # noqa: E402


class FakeLLM:
    """Offline stand-in for UI development: no API calls, real engine numbers."""

    def __init__(self, bundle):
        self.tools = EngineTools(bundle)
        self.offers = {"buyer": iter([11.2, 11.9]), "seller": iter([12.8, None])}

    def complete(self, role, system, user, tools=None, handler=None, max_tokens=0):
        if role in ("buyer", "seller"):
            cpm = next(self.offers[role])
            if role == "seller" and cpm is None:
                return LLMResult(json.dumps({"cpm": 11.9, "message": "Fine, 11.90 it is.", "accept": True}))
            return LLMResult(json.dumps({"cpm": cpm, "message": f"[fake] ${cpm:.2f} works for the flight.", "accept": False}))
        plan = handler("get_plan", {"round": 2 if role == "analyst" else 1}) if handler else "{}"
        p = json.loads(plan)
        alloc = ", ".join(f"{c} ${v:,}/wk" for c, v in p["allocation"].items())
        return LLMResult(f"[fake {role}] Plan: {alloc}. Lift {p['lift_pct']:+.1f}% vs even split.")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8000)
    ap.add_argument("--fake", action="store_true", help="offline fake agents (UI development)")
    ap.add_argument("--no-fallback", action="store_true", help="fail loudly instead of replaying recordings")
    a = ap.parse_args()
    bundle = json.loads((ROOT / "web" / "bundle.json").read_text())
    llm = FakeLLM(bundle) if a.fake else llm_from_env(allow_fallback=not a.no_fallback)
    srv = make_server(DemoSession(llm, bundle, EventBus()), ROOT / "web", "127.0.0.1", a.port)
    mode = "FAKE agents" if a.fake else f"live Claude ({llm.model}), fallback {'off' if a.no_fallback else 'on'}"
    print(f"Demo running at http://127.0.0.1:{a.port}  [{mode}]  Ctrl+C to stop")
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()
