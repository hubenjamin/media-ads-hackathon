# Agents Buy Media: hackathon demo

**Agents Buy Media** turns one campaign brief into a measured media plan. Claude agents plan a cross-channel budget, negotiate a direct CTV buy against a rate card, and pause for human approval before anything is sent. Under the agents sits a deterministic engine: adstock and saturation response curves per channel, an optimizer that equalizes marginal returns, and a two-week checkpoint that refits and proposes capped budget shifts. A truth check compares platform-reported ROAS with incremental ROI. Built and evaluated on synthetic data, with honest limits shown, and an automatic recorded-run fallback for reliable demos.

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
