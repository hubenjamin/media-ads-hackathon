# Agents Buy Media: hackathon demo

Claude agents plan a cross-channel media budget from one brief, negotiate a direct buy (a human approves), and reallocate budget every two weeks from fitted response curves. All data is synthetic with known ground truth.

## Run the demo
    .venv/bin/python scripts/serve_demo.py            # http://127.0.0.1:8000 (live Claude from .env)
    .venv/bin/python scripts/serve_demo.py --fake     # offline fake agents, for UI work only
    .venv/bin/python scripts/serve_demo.py --no-fallback   # fail loudly instead of replaying (rehearsal)

Open the page, click **Run demo**, watch Planner -> Buyer/Seller -> your **Approve** click -> **Advance 2 weeks** (Analyst).
Needs `ANTHROPIC_API_KEY` (and optionally `ANTHROPIC_API_BASE`, `DEMO_MODEL`, `DEMO_TIMEOUT`) in `.env`.

**Automatic fallback:** if a live call fails, the agent's last recorded answer is replayed instantly and the page shows an amber "Replaying recorded run" badge. After the first failure the API is skipped for 60 s.
Refresh the recording after changing prompts: `.venv/bin/python scripts/record_demo.py` (a few cents; review `demo/recording.jsonl`, then commit).

## Layout
- `src/mediamix/` engine: simulator, fit, optimizer, evaluation, bundle export (`scripts/build_bundle.py` -> `web/bundle.json`)
- `src/mediamix/agents/` agents: `llm.py` (tool loop, record/replay), `tools.py` (engine tools), `negotiation.py`, `agents.py`, `session.py`, `server.py`
- `web/` dashboard (`index.html`, `agent-panel.js`) and the JS optimizer
- `docs/demo-script.md` the 3-minute script; `docs/superpowers/` specs and plans

## Tests
    .venv/bin/python -m pytest -q
    node --test web/optimizer.test.js web/dashboard-logic.test.js
