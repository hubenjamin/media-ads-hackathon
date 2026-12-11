# Oasis setup (do once; needs your browser sign-in)

Status: files are written; the Oasis workspace has NOT been configured yet (needs authentication).

## 1. Connect the MCP (you run these)
    claude mcp add --scope user --transport http oasis https://mcp.joinoasis.com/mcp
    # new session: /mcp -> oasis -> Authenticate (browser sign-in, choose workspace, approve)

## 2. Create the team (Oasis MCP tools; the live `tools/list` is authoritative)
1. `get_workspace`, `list_agents` (confirm the workspace, avoid duplicates).
2. `list_tool_types`: is an email toolkit connected? If yes, give the Buyer that toolkit. If not, the "send" step is a chat message the human must answer with "approve".
3. `save_workspace_skill` for each file in `oasis/skills/` (`guardrails`, `rate-cards`, `engine-bundle`). Regenerate `engine-bundle` first with `.venv/bin/python scripts/make_oasis_skill.py` whenever the bundle changes.
4. `create_agent` x4 from `oasis/agents/*.md` (Planner, Buyer, Seller, Analyst): system prompt = file contents; set `budget_amount_usd` caps.
5. `assign_workspace_skills`: Planner and Analyst get guardrails + engine-bundle; Buyer gets guardrails + rate-cards; Seller gets rate-cards.
6. `set_agent_tool_mode` on the Buyer's send/email tool: mode `ask` (this is the human approval gate).
7. `create_room` (private) with the four agents and you.
8. `build_workflow` for the two-week cadence: Analyst step, then a human approval step.

## 3. Verify in the room
- Post "Q1 launch, $150K, DTC skincare, awareness + sales, US": Planner replies with the Round 1 allocation exactly as in `web/bundle.json`, and says "assuming 65% gross margin".
- Post "Plan a launch for skincare": Planner asks exactly one question and gives no allocation.
- Ask the Buyer to negotiate CTV: deal CPM between $10.50 and $12.50 within 4 exchanges, then it stops and waits for "approve" without sending.
- Say "Advance 2 weeks": Analyst reports the Round 2 allocation, within caps, and names the over-credited and geo-test channels.
