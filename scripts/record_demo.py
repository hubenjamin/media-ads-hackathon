"""Run the whole demo flow against the live API once and save demo/recording.jsonl (used as the offline fallback).

    .venv/bin/python scripts/record_demo.py
Costs a few cents. Review demo/recording.jsonl before committing it.
"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "src"))

from mediamix.agents.llm import llm_from_env  # noqa: E402
from mediamix.agents.session import DemoSession, EventBus  # noqa: E402

BRIEF = "Q1 launch, $150K, DTC skincare, awareness + sales, US"
out = ROOT / "demo" / "recording.jsonl"
out.parent.mkdir(exist_ok=True)
out.write_text("")
llm = llm_from_env(record_path=out, replay_path=Path("/nonexistent"), allow_fallback=False)
bundle = json.loads((ROOT / "web" / "bundle.json").read_text())
bus = EventBus()
s = DemoSession(llm, bundle, bus)
print(f"recording with {llm.model} ...")
s.start(BRIEF, background=False)
print("approval gate:", "reached" if s.stage == "awaiting_approval" else f"NOT reached (stage={s.stage})")
s.approve()
s.advance(background=False)
events = bus.snapshot(0)
errors = [e for e in events if e["type"] == "error"]
for e in events:
    if e["type"] == "agent_message":
        print(f"\n[{e['agent']}] {e['text']}")
    elif e["type"] == "negotiation_turn":
        print(f"[{e['speaker']}] ${e['cpm']:.2f} {'(clamped) ' if e['clamped'] else ''}{'(scripted fallback) ' if e['fallback'] else ''}- {e['message']}")
    elif e["type"] == "deal":
        print(f"[deal] {e['status']} cpm={e['cpm']} extra_impressions={e['extra_impressions_pct']}%")
print(f"\n{len(events)} events, {len(errors)} errors; {sum(1 for _ in out.open())} calls recorded -> {out}")
sys.exit(1 if errors else 0)
