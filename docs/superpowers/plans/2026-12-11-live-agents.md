# Live Agents Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (user chose inline execution). Steps use checkbox syntax.

**Goal:** Real Claude agents (Planner, Buyer/Seller, Analyst) driving the existing engine, with a live panel, human approval, and automatic recorded-run fallback.
**Architecture:** `src/mediamix/agents/` (llm, tools, negotiation, agents, session, server) over the existing bundle/optimizer; stdlib SSE server; panel added to `web/index.html`.
**Tech Stack:** Python >=3.9, `anthropic` SDK, pytest; vanilla JS.
**Spec:** `docs/superpowers/specs/2026-12-11-live-agents-design.md`

## Global Constraints
- Model default `claude-opus-5-5` (`DEMO_MODEL` overrides); non-streaming `max_tokens` <= 16000; plain `client.messages.create`; no forced `tool_choice`, no `temperature`, no prefill.
- Credentials from `.env` (`ANTHROPIC_API_KEY`, `ANTHROPIC_API_BASE` -> `base_url`); never log or record keys or the base URL.
- Seller floor $10.50, buyer walk-away $12.50, target $11.20, ask $14.00 (CTV); at most 4 exchanges; code clamps and enforces.
- Agents quote engine numbers only; the Planner asks exactly one question if the brief has no budget.
- Replayed output is always flagged `replayed: true` and shown with a badge.
- Python 3.9: `from __future__ import annotations`, `Optional`.

## Review Focus
1. API failure mid-run (timeout, 5xx, bad key) -> automatic replay, never a hang or a stack trace in the page. (Task 1, 5)
2. Model output that is not valid JSON or violates the floor/walk-away -> clamped/retried by code, never trusted. (Task 3)
3. Approve clicked twice, or before it is requested, or Advance before a plan exists. (Task 5)
4. Brief with no budget or a budget outside 50-150% of $150K. (Task 4)
5. Replay recording missing for a call -> clear "no recording" error event, not a crash. (Task 1)

### Task 1: LLM runtime with record/replay fallback
**Files:** Create `src/mediamix/agents/__init__.py`, `llm.py`, `tests/test_llm.py`; Modify `pyproject.toml` (dep `anthropic`).
**Interfaces:** Produces `LLMResult(text: str, tool_calls: list[dict], replayed: bool)`; `LLMUnavailable(RuntimeError)`; `LLM(client=None, model: str = "claude-opus-5-5", record_path: Optional[Path] = None, replay_path: Optional[Path] = None, allow_fallback: bool = True)`; `LLM.complete(role: str, system: str, user: str, tools: Optional[list] = None, handler: Optional[Callable[[str, dict], str]] = None, max_tokens: int = 4000) -> LLMResult` (manual tool loop, max 6 turns, appends one JSONL record per call: `{key, role, text, tool_calls}`); `llm_from_env(env_path: Path = Path(".env")) -> LLM`.
- [ ] Tests (fake client object with `.messages.create`): `test_live_call_returns_text_and_records`; `test_tool_loop_runs_handler_and_returns_final_text`; `test_failure_replays_exact_key_and_flags_replayed`; `test_failure_replays_next_recording_for_role_when_key_differs`; `test_failure_without_recording_raises_llm_unavailable`; `test_allow_fallback_false_reraises`; `test_recording_never_contains_api_key`; `test_env_loader_maps_api_base_to_base_url` (using a tmp .env, assert client base_url, no values printed).
- [ ] RED, implement (key = sha256 of role|system|user), GREEN, commit.

### Task 2: Python scenario + brief parsing + engine tools
**Files:** Create `src/mediamix/scenario.py`, `src/mediamix/agents/tools.py`, `tests/test_scenario.py`, `tests/test_tools.py`.
**Interfaces:** `scenario(bundle: dict, round_idx: int, budget_mult: float = 1.0, margin: Optional[float] = None, min_share: Optional[dict] = None, max_share: Optional[dict] = None, use_caps: bool = False) -> dict` (same fields as JS `scenario`: ok, error, alloc, liftPct as `lift_pct`, profit, saturated, ...); `parse_brief(text: str) -> dict` (`budget`, `margin`, `awareness`, `sales`); `EngineTools(bundle)` with `definitions() -> list[dict]` (Claude tool schemas: `get_plan`, `run_scenario`, `truth_check`, `model_quality`) and `call(name: str, args: dict) -> dict`.
- [ ] Tests: scenario default reproduces `bundle.rounds[0].lift_pct` (±0.1) and allocation (±$2); round 2 within caps at multipliers 0.5 and 1.5; infeasible locks return `ok False` mentioning shift caps in round 2; `parse_brief` budget/margin/missing budget; tools reject unknown tool names and bad arguments with `{"error": ...}`; `model_quality` includes the saturation "not met" fact.
- [ ] RED, implement, GREEN, commit.

### Task 3: Negotiation (Buyer vs Seller) with code-enforced limits
**Files:** Create `src/mediamix/agents/negotiation.py`, `tests/test_negotiation.py`.
**Interfaces:** `RateCard(item, ask, floor, target, walk_away)`; `CTV = RateCard("CTV (premium streaming)", 14.00, 10.50, 11.20, 12.50)`; `Deal(status: str, cpm: Optional[float], turns: list, extra_impressions_pct: Optional[float])`; `negotiate(llm: LLM, card: RateCard, weekly_spend: float, flight_weeks: int, emit: Callable[[dict], None], max_turns: int = 4) -> Deal`. Each speaker returns JSON `{"cpm": number, "message": str, "accept": bool}`; code extracts the first JSON object, clamps seller cpm >= floor and buyer cpm <= walk_away (marking `clamped`), retries once on unparseable output, then falls back to a scripted concession.
- [ ] Tests with a scripted fake LLM: reaches a deal between floor and walk-away; seller offer below floor is clamped to floor; buyer offer above walk-away is clamped; garbage output retried then scripted; no deal when exchanges run out; deal CPM always within [floor, walk_away]; `extra_impressions_pct` equals `(ask/deal - 1)*100` rounded to 1 dp.
- [ ] RED, implement, GREEN, commit.

### Task 4: Planner and Analyst agents
**Files:** Create `src/mediamix/agents/agents.py`, `tests/test_agents.py`.
**Interfaces:** `run_planner(llm, tools: EngineTools, brief: str, emit) -> dict` (`{"text", "needs_clarification": bool, "scenario_args": Optional[dict]}`); `run_analyst(llm, tools, emit) -> dict` (`{"text"}`); prompts as module constants. If `parse_brief` finds no budget the Planner runs with no tools and a one-question instruction (code-decided); a budget outside 50-150% of $150K yields a message saying the demo range, no LLM plan. Tool calls are emitted as events `{type: "tool_call", agent, name, args, result_summary}`.
- [ ] Tests with fake LLM: no-budget brief -> `needs_clarification` True and zero tool definitions passed; out-of-range budget -> range message and no LLM call; normal brief passes tool defs and system prompt containing "never compute numbers"; analyst gets round-2 context and tools.
- [ ] RED, implement, GREEN, commit.

### Task 5: Session, event bus, approval gate, HTTP/SSE server
**Files:** Create `src/mediamix/agents/session.py`, `server.py`, `tests/test_session.py`, `tests/test_server.py`, `scripts/serve_demo.py`.
**Interfaces:** `EventBus` (`emit(event: dict)`, `snapshot(since: int) -> list`, `wait(since, timeout)`); `DemoSession(llm, bundle, bus)` with `start(brief)`, `approve()`, `advance()`; stages emit `{type: "stage"|"agent_message"|"tool_call"|"negotiation_turn"|"approval_request"|"approved"|"set_controls"|"advance"|"error"|"done", ...}`; `make_server(session_factory, web_dir: Path, host: str, port: int)` serving static `web/` plus `POST /api/start {brief}`, `POST /api/approve`, `POST /api/advance`, `GET /api/events?since=N` (SSE), `GET /api/status`. Approval: negotiation ends with an `approval_request`; no "approved" event and no deal confirmation until `approve()`; second `approve()` is a no-op; `advance()` before a plan emits an `error` event.
- [ ] Tests (fake LLM, real server on port 0, urllib): start -> events include planner message then negotiation turns then `approval_request`; no `approved` before POST approve; double approve yields one `approved`; advance before start yields `error`; replayed LLM results carry `replayed: true` through events; SSE endpoint streams events with `data:` lines; LLM failure without recording yields an `error` event, server stays up.
- [ ] RED, implement, GREEN, commit.

### Task 6: Agent panel in the dashboard
**Files:** Modify `web/index.html`; Create `web/agent-panel.js`.
**Interfaces:** Consumes the Task 5 endpoints/events. Panel: transcript with agent chips (Planner/Buyer/Seller/Analyst), tool-call lines, deal card ("CPM $14.00 → $X, N% more impressions"), Approve button enabled only after `approval_request`, "replaying recorded run" badge when any event has `replayed`, "Run demo" button posting the brief textarea. On `set_controls` events set budget slider/margin; on `advance` switch to round 2. Hidden entirely when `/api/status` is unreachable (static mode keeps working).
- [ ] Verify: serve with a scripted fake LLM (`scripts/serve_demo.py --fake`), headless Chrome screenshot after a run shows transcript, deal card and enabled Approve; static `python3 -m http.server` mode still renders the dashboard without the panel.
- [ ] Commit.

### Task 7: Record the demo run, docs, rehearsal command
**Files:** Create `scripts/record_demo.py`, `demo/recording.jsonl`; Modify `docs/demo-script.md` (replace Oasis/Base44 steps with the single-command flow), `README.md` (run instructions).
- [ ] `scripts/record_demo.py` runs the full scripted flow live once (brief -> negotiation -> approve -> advance) writing `demo/recording.jsonl`; run it for real against the configured endpoint (a few cents), inspect that no key/base URL appears in the file.
- [ ] Offline check: run the server with the API key unset/invalid and confirm the full flow completes via replay with the badge.
- [ ] Update demo script, remove Oasis/Base44 steps; full suites green; commit.

## Self-Review
Spec coverage: agents (T3-T4), approval and SSE (T5), fallback + badge (T1, T5, T6), record (T7). Non-goals untouched.
