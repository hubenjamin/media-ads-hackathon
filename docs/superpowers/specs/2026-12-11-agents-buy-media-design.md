# Agents Buy Media — Design

Hackathon: Madison Avenue, NYC, 2026-12-11. Track: "Agents Buy Media: AI agents that plan, negotiate and buy media from a single brief." Sponsor platform: Oasis (mandatory). Build target: Base44. Date written: 2026-12-11. Status: DRAFT, awaiting approval.

## 1. Intent and why

Growth leads at DTC brands ($10M–$50M revenue, $30K–$300K/month ad spend, no data scientist) cannot justify their cross-channel budget split. Existing tools report (Supermetrics, Triple Whale), execute (Concord, Trade Desk), or need data scientists (Meridian, Robyn). Platform ROAS is self-graded and over-credits (PMax). Nothing goes from one brief to a plan grounded in the brand's own response curves.

Product: from one brief, agents plan a channel mix, negotiate direct buys (human-approved), and re-allocate budget by measured performance. The core analytical output is each channel's saturation point (budget vs revenue) and marginal ROI. A dashboard shows results and recommendations directly. Source: `report.md` (pain-point quotes 2, 3, 10–12, platform "zero transparency" bonus quote).

Positioning: an independent cross-channel referee. It does NOT claim to beat Meta/Google in-platform optimization.

## 2. Goals, non-goals, anti-goals

Goals
- Brief → plan → negotiation → approved buy → re-allocation, end to end in about a 3-minute demo.
- Per-channel response curves (adstock + Hill saturation), saturation point, marginal ROI.
- Headline number: projected revenue lift from reallocation at equal spend.
- Honest evaluation numbers on synthetic data with known ground truth.

Non-goals
- Real ad-platform connectors, real purchases, real email sending (mock "sent" state is enough).
- Full Bayesian MMM. Live in-browser curve refitting.
- Beating platform models on real data.

Anti-goals (failure even if it technically works)
- LLM computing allocations or numbers (numbers must come from deterministic code).
- Claiming the demo proves real-world superiority over Meta/Google.
- Autonomous spend without a human approval gate.

## 3. Constraints

- Oasis is mandatory; agents live there. Oasis exposes 50 MCP tools (agents, rooms/messaging, workflows, skills, tool modes, connections). It has no media/ads tools. Docs: docs.joinoasis.com (mcp, tool-reference, workspace). The live `tools/list` is authoritative.
- Build target is Base44 (built-ins per report: InvokeLLM, SendEmail, file upload, Google Sheets connector). Backend and compute limits NOT verified.
- One day. Small team; one person owns MMM/Python.
- Data is simulated (hidden true curves), so recovery can be measured.

## 4. Approaches considered

- A. Everything live in Base44 JS (simulate, fit, optimize). Single artifact, all real; but browser curve fitting is the riskiest piece.
- B. Precompute in Python, present in Base44. Robust math; slider/advance are replays.
- C. Hybrid (CHOSEN by the user). Python offline: simulated data, fits, uncertainty, evaluation metrics, round-2 refit. Base44 live: equal-marginal-ROI optimizer, sliders, channel locks, UI. Refit on "Advance 2 weeks" loads precomputed results; say so honestly if asked.

## 5. Architecture (assistant's call, to confirm)

```
Python (this repo, offline) → data, fitted params + bands, eval metrics, round-2 fit  (JSON)
Base44 app                  → dashboard, live optimizer/sliders, engine; acts as an MCP client of Oasis (like Claude)
Oasis                       → Planner / Buyer / Seller / Analyst teammates in one private room, workflow, approval gates
```

Rule: **agents decide and explain; deterministic code computes.** Base44 runs the engine and posts structured results into the Oasis room (`send_message`); agents reason, negotiate, and explain over them; Base44 reads replies (`list_messages`) and renders them. Fitted parameters and rules also live in Oasis workspace skills.

Agents (Oasis teammates)
- Planner: parses brief into goal, budget, constraints, channels; explains the engine's plan.
- Buyer: negotiates per direct line item with target and walk-away CPMs; its send tool is set to "ask" (`set_agent_tool_mode`), which is the human approval gate.
- Seller (simulated): counters within its rate-card floor.
- Analyst: after "Advance 2 weeks," explains curve changes, proposes a capped shift, flags over-credited channels.

Oasis features used: `create_agent`, `create_room`, skills (`save_workspace_skill`, `assign_workspace_skills`) for rules (max 10–20% shift per cycle, walk-away logic), tool modes for approval, `build_workflow` for the two-week cadence, per-agent `budget_amount_usd` caps.

## 6. Demo flow (about 3 minutes)

1. Paste brief ("Q1 launch, $150K, DTC skincare, awareness + sales, US").
2. Headline: "Reallocating at the same spend lifts projected revenue by $X (+Y%)."
3. Curves: current spend dot per channel slides toward equal marginal ROI on "Optimize"; saturated channels visibly flatten. Slider on total budget; lock a channel (e.g. Meta ≥ 30%); lift recomputes live.
4. Negotiation: buyer vs seller timeline in the Oasis room, ending in a deal card (e.g. CPM $14 → $11.20); human approval before "send."
5. Truth check: platform-reported ROAS next to model incremental ROI; red "over-credited" flag on the worst channel.
6. "Advance 2 weeks": new data, refit, curves move, capped shift proposed with uncertainty bands and a suggested geo test where data is thin.

## 7. Data and model

- Simulator: about 5 channels (e.g. search, Meta, TikTok, CTV, retail media), weekly spend and revenue, hidden Hill + adstock params, noise, an over-crediting factor for platform-reported ROAS. Primary data source. CSV upload is a stretch goal.
- Fit: adstock + Hill per channel (Python). Output: parameters, uncertainty bands, saturation point, marginal ROI.
- Optimizer: equal marginal ROI, with channel locks and a per-cycle shift cap.
- Cadence: two-week checkpoints (reads of adstock and learning periods make one week too noisy); monthly budget commit. UI says "Advance 2 weeks."

## 8. Evaluation (shown honestly as synthetic-data proof)

- Parameter recovery: fitted vs true saturation points and marginal ROI; platform ROAS error shown for contrast.
- Holdout forecast: fit weeks 1–N, predict next weeks, report MAPE vs a naive baseline.
- Decision backtest: allocation vs even split and last-month split under the true curves.
- Roadmap (stated, not demoed): geo holdout or lift tests as real-world ground truth.

## 9. Open risks and unknowns

- Whether Base44 can act as an MCP client with Oasis's browser OAuth flow. Not scored, so this is a stretch goal; default is the side-by-side room view (see 9a).
- Base44 backend/compute limits unverified.
- Which Oasis tool types exist (`list_tool_types`) not yet checked; no workspace connected yet.
- Oasis credit cost of `send_message` waking teammates during the demo.

## 9a. User decisions (2026-12-11)

- A live Base44-to-Oasis connection is NOT scored. Skip the OAuth/MCP-client spike. Default: show the Oasis room side by side with the Base44 dashboard; Oasis agents still do the real planning/negotiation there. Engine results reach the room via a pasted/structured message or agent skills, whichever is simplest. Live integration stays a stretch goal.
- Oasis/LLM budget for the demo is unlimited (sponsor covers cost). Negotiation uses real LLM turns; a recorded run remains only as a failure-mode backup.
- Status: user has not yet approved the design doc.

## 9b. Builder-check resolutions (assistant's calls)

- Awareness: optimizer maximizes revenue; "awareness" in the brief becomes a minimum-spend floor on upper-funnel channels (e.g. CTV, TikTok). No reach model.
- Headline baseline: even split. Lift computed on fitted curves; true-curve numbers appear only in Evaluation (section 8).
- Optimizer fallback: Python also precomputes a grid of allocations so sliders work if Base44 cannot run the optimizer live.
- Negotiation: real LLM turns by default; keep a recorded run as a failure-mode fallback, with the approval gate still real.

## 10. Left to the builder

Channel list and parameter values, UI layout, simulator noise levels, exact skill text, negotiation script, visual style, data JSON schema.
