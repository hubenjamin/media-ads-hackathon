# Live agents demo (standalone) — Design

Supersedes the Oasis/Base44 parts of `2026-12-11-agents-buy-media-design.md` (user decision 2026-12-11: drop Oasis and Base44). The engine, bundle, optimizer and dashboard are unchanged.

## Intent
A hackathon demo where real Claude agents plan, negotiate and explain, all from this repo, with one command to run and one page to show.

## Goals
- Planner, Buyer, Seller, Analyst agents on the Claude Messages API (manual tool loop, `claude-opus-5-5` default, `DEMO_MODEL` overrides), credentials and base URL from `.env` (`ANTHROPIC_API_KEY`, `ANTHROPIC_API_BASE`).
- Agents decide and explain; deterministic code computes and enforces (engine tools for numbers; code enforces seller floor $10.50 and buyer walk-away $12.50).
- Human approval gate in the page before anything is "sent".
- Live agent panel in `web/index.html` fed by Server-Sent Events from a stdlib server.
- **Automatic fallback:** every LLM call is recorded to JSONL; if a live call fails, replay the recorded answer (exact key match, else next unused recording for that role) and mark the event `replayed` so the page shows a "replaying recorded run" badge. A committed `demo/recording.jsonl` makes this work on a fresh clone.

## Non-goals
Managed Agents, auth, multi-user sessions, real email/IO sending, new frameworks (stdlib server only), changing the engine.

## Anti-goals
LLM-produced numbers in the plan; silent fallback (the badge is mandatory); an approval that can be bypassed; secrets in recordings or logs.

## Approaches
A. Managed Agents (rejected: tools are local code; custom API base may not support beta endpoints). B. Messages API tool loop with a thin local runtime (chosen). C. LangGraph/ADK (rejected: extra dependency, little gain for four short agents).

## Decisions (assistant's calls)
- Negotiation turns are JSON objects parsed from the model's text, then validated and clamped by code; at most 4 exchanges; no deal if floor and walk-away do not overlap with offers.
- Planner is given no tools and told to ask exactly one question when the brief has no budget (code decides from `parse_brief`).
- Session state is one global in-memory session; "Advance 2 weeks" uses precomputed round 2 from the bundle.
- Thinking effort `low` for latency (falls back to default if the endpoint rejects it).

## Left to the builder
Prompt wording, UI styling of the panel, event schema details.
