# Agents Buy Media Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A demo where Oasis agents turn one brief into a channel plan, negotiate a direct buy (human-approved), and reallocate budget from fitted response curves, shown on a Base44 dashboard.

**Architecture:** Python (this repo) simulates data with hidden true curves, fits an adstock + Hill model, runs the optimizer and evaluation, and exports one `bundle.json`. A JS port of the optimizer runs live in Base44 for sliders and channel locks. Four Oasis teammates (Planner, Buyer, Seller, Analyst) reason and negotiate in one private room; the Oasis room is shown side by side with the dashboard.

**Tech Stack:** Python >=3.9, numpy, scipy, pytest; plain ES-module JS tested with `node --test`; Base44 (UI); Oasis (agents, via MCP).

**Spec:** `docs/superpowers/specs/2026-12-11-agents-buy-media-design.md`

## Global Constraints

- Agents decide and explain; deterministic code computes. No LLM-produced numbers in the plan or headline.
- Channels, exactly: `search`, `meta`, `tiktok`, `ctv`, `retail`.
- Plan budget $150,000 over an 8-week flight, so weekly budget = 18,750. Optimizer works in weekly spend; plan tables multiply by 8.
- Headline lift baseline: even split, computed on fitted curves. True-curve numbers appear only in `eval`.
- Awareness: `ctv` and `tiktok` each get a minimum of 10% of weekly budget. Objective is revenue only.
- Cadence: two-week checkpoints. Per-cycle shift cap defaults to 20% of a channel's previous allocation, tightened to 10% for channels whose curve band is wide (relative band width at the previous allocation > 0.5). Applies to round 2 only; round 1 is uncapped (floors and per-channel max shares still apply).
- Baseline (organic) revenue = intercept + linear weekly trend + annual seasonal term (sin and cos, period 52 weeks). Simulator truth: `40000 + 150*t + 4000*sin(2*pi*t/52)`.
- Gross margin input `margin`: taken from the brief when stated, otherwise default 0.65 (the Planner says the assumption aloud); validated in (0, 1]. Break-even marginal ROI = 1/margin; `saturated` means the optimum's marginal ROI < 1/margin. The allocation objective is unchanged (fixed budget); margin drives `saturated` and profit figures.
- Hill shape `s` is bounded to (0, 1] so each response is concave and equal-marginal-ROI is the global optimum. Fit fixes `s = 0.8`.
- Saturation spend = weekly spend at which response reaches 80% of `vmax`.
- Human approval gate = Buyer's send tool mode "ask" in Oasis. No real email is sent.
- Python must run on `requires-python >=3.9`. Use `.venv/bin/python`.
- Synthetic data only; never claim real-world superiority over Meta/Google.

## Review Focus

1. A channel with all-zero spend in history: fit must not crash; that channel is flagged `identified=False`. (Task 3)
2. Floors/locks that cannot fit the budget (sum of lows > budget, or sum of highs < budget): raise a clear `InfeasibleError`, never return a bad allocation. (Task 4)
3. Budget beyond break-even everywhere (marginal ROI < 1/margin at optimum): still allocates the full budget and sets `saturated=True` so the UI can say "budget exceeds saturation." (Task 4)
4. Rounded dollar allocations must sum exactly to the budget. (Task 4)
5. A brief with no budget or no recognizable goal: Planner asks one clarifying question and does not invent a number. (Task 9)

---

## File Structure

```
pyproject.toml                         modify: deps + pytest config
src/mediamix/__init__.py               create
src/mediamix/curves.py                 adstock, Hill, marginal ROI, saturation spend
src/mediamix/simulate.py               true params, Dataset, simulate()
src/mediamix/fit.py                    fit_mmm(), predict(), bands
src/mediamix/optimize.py               allocate(), bounds_from(), round_to_dollars()
src/mediamix/evaluate.py               parameter_recovery(), holdout_mape(), backtest()
src/mediamix/export.py                 build_bundle()
scripts/build_bundle.py                writes web/bundle.json
scripts/make_fixtures.py               writes tests/fixtures/optimizer_cases.json
tests/test_*.py                        one per module
web/optimizer.js, web/optimizer.test.js  JS port + parity test
web/bundle.json                        generated, committed
oasis/                                 agent prompts, skills, SETUP.md
docs/demo-script.md                    3-minute script + fallbacks
```

---

### Task 1: Curves

**Files:** Create `src/mediamix/__init__.py`, `src/mediamix/curves.py`, `tests/test_curves.py`; Modify `pyproject.toml` (deps `numpy`, `scipy`; dev `pytest`; `[tool.pytest.ini_options] pythonpath=["src"]`).

**Interfaces:**
- Produces: `ChannelParams(vmax: float, k: float, s: float, theta: float)` frozen dataclass; `adstock(spend: np.ndarray, theta: float) -> np.ndarray`; `hill(a, vmax, k, s)`; `steady_response(x: float, p: ChannelParams) -> float` (weekly revenue at constant weekly spend x, i.e. `hill(x/(1-theta))`); `marginal_roi(x: float, p: ChannelParams) -> float` (analytic d/dx of `steady_response`); `saturation_spend(p: ChannelParams) -> float`.

- [ ] **Step 1: Write failing tests.** `test_adstock_geometric`: `adstock([1,0,0],0.5) == [1,0.5,0.25]`. `test_hill_half_at_k`: `hill(k,vmax,k,s) == vmax/2`. `test_marginal_roi_matches_numeric`: analytic equals central difference of `steady_response` within 1e-4 relative at x=3000 for `ChannelParams(30000,4000,0.8,0.3)`. `test_saturation_spend_hits_80pct`: `steady_response(saturation_spend(p), p) == 0.8*p.vmax` within 1e-6. `test_marginal_roi_decreasing`: strictly decreasing over x in [100, 50000].
- [ ] **Step 2:** Run `.venv/bin/python -m pytest tests/test_curves.py -v`. Expected: FAIL (module missing).
- [ ] **Step 3:** Implement per Interfaces. Closed form: `saturation_spend = k * 4**(1/s) * (1-theta)`.
- [ ] **Step 4:** Run the same command. Expected: all PASS.
- [ ] **Step 5:** `git add pyproject.toml src tests && git commit -m "feat: adstock and Hill curves"`

### Task 2: Simulator

**Files:** Create `src/mediamix/simulate.py`, `tests/test_simulate.py`.

**Interfaces:**
- Consumes: `ChannelParams`, `adstock`, `hill` from Task 1.
- Produces: `CHANNELS: list[str]`; `TRUE_PARAMS: dict[str, ChannelParams]` with `s` in 0.7–0.9, `theta` in 0.1–0.6, `vmax`/`k` chosen so the saturation spends differ clearly across channels (e.g. search saturates earliest, ctv latest) and the even split at 3,750/channel is visibly suboptimal; `OVERCREDIT: dict[str,float]` = search 2.3, meta 1.5, tiktok 1.2, ctv 0.8, retail 1.1; `TRUE_BASELINE = (40000.0, 150.0, 4000.0, 0.0)` as (intercept, weekly trend, sin coef, cos coef; period 52); `@dataclass Dataset(spend: dict[str,np.ndarray], revenue: np.ndarray, baseline: np.ndarray, platform_revenue: dict[str,np.ndarray], true_contrib: dict[str,np.ndarray])`; `simulate(weeks: int, seed: int, base_alloc: Optional[dict[str,float]] = None, start_week: int = 0) -> Dataset` (week index t = `start_week + i`, so round-2 data continues the trend and season). Spend per channel per week = `base_alloc[ch]` × lognormal(σ=0.4) (default base = weekly budget / 5); revenue = `baseline` + sum of channel contributions + Gaussian noise (σ = 3% of mean revenue); `platform_revenue[ch] = true_contrib[ch] * OVERCREDIT[ch]` × lognormal(σ=0.1).

- [ ] **Step 1: Tests.** `test_shapes_and_determinism` (same seed → identical arrays; lengths == weeks; keys == CHANNELS). `test_revenue_decomposes`: `revenue - data.baseline - sum(true_contrib)` has std < 5% of mean revenue. `test_baseline_continues_across_rounds`: `simulate(4, seed, start_week=52).baseline[0]` equals `TRUE_BASELINE` evaluated at t=52. `test_even_split_is_suboptimal_under_truth`: `sum(steady_response(3750, TRUE_PARAMS[c]))` is less than the best of 200 random allocations summing to 18,750 (guards the demo's lift).
- [ ] **Step 2:** Run `pytest tests/test_simulate.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Contribution = `hill(adstock(spend, theta), vmax, k, s)`.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `feat: synthetic media simulator`.

### Task 3: Fit

**Files:** Create `src/mediamix/fit.py`, `tests/test_fit.py`.

**Interfaces:**
- Consumes: `Dataset`, `ChannelParams`, curves.
- Produces: `@dataclass FitResult(params: dict[str,ChannelParams], baseline_coefs: tuple[float,float,float,float], identified: dict[str,bool], boot_params: list[dict[str,ChannelParams]])` (baseline_coefs ordered as `TRUE_BASELINE`); `fit_mmm(data: Dataset, n_boot: int = 30, seed: int = 0) -> FitResult`; `predict(fit: FitResult, spend: dict[str,np.ndarray], start_week: int = 0) -> np.ndarray`; `curve_band(fit: FitResult, channel: str, xs: np.ndarray) -> tuple[np.ndarray, np.ndarray]` (10th/90th percentile of `steady_response` across `boot_params`); `rel_band_width(fit: FitResult, channel: str, x: float) -> float` (`(hi - lo) / point` at spend x).
- Method: joint `scipy.optimize.least_squares` on total revenue; estimate `vmax, k, theta` per channel plus the four baseline coefficients; `s` fixed 0.8; bounds `theta` in [0, 0.8], `vmax,k > 0`. Bootstrap = residual bootstrap, refit `n_boot` times.

- [ ] **Step 1: Tests.** `test_fit_predicts_in_sample`: on `simulate(52, seed=7)`, in-sample MAPE < 8%. `test_zero_spend_channel_does_not_crash`: zero out `ctv` spend, fit returns, `identified["ctv"] is False`, other channels `True`. `test_band_contains_point_curve`: `lo <= steady_response(x, params) <= hi` at x=3750 for every identified channel. `test_baseline_trend_recovered`: fitted weekly trend (`baseline_coefs[1]`) within ±40% of 150. `test_organic_not_credited_to_paid`: sum over history of fitted channel contributions is within 15% of the sum of `true_contrib`.
- [ ] **Step 2:** Run `pytest tests/test_fit.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. Unidentified channels get a fixed prior `ChannelParams(0.0, 1.0, 0.8, 0.0)` and are excluded from the fit.
- [ ] **Step 4:** Run. Expected: PASS. If in-sample MAPE fails, adjust simulator identifiability (history length, spend variance) before touching thresholds.
- [ ] **Step 5:** Commit `feat: joint adstock+Hill fit with bootstrap bands`.

### Task 4: Optimizer

**Files:** Create `src/mediamix/optimize.py`, `tests/test_optimize.py`.

**Interfaces:**
- Consumes: `ChannelParams`, `marginal_roi`, `steady_response`.
- Produces: `class InfeasibleError(ValueError)`; `@dataclass Allocation(x: dict[str,float], marginal_roi: dict[str,float], lam: float, revenue: float, profit: float, saturated: bool)`; `allocate(params: dict[str,ChannelParams], budget: float, lo: dict[str,float], hi: dict[str,float], margin: float = 0.65) -> Allocation` (raises `ValueError` if margin not in (0, 1]); `bounds_from(channels: list[str], budget: float, floor_share: dict[str,float] = {}, max_share: dict[str,float] = {}, baseline: Optional[dict[str,float]] = None, cap_pct: Optional[dict[str,float]] = None) -> tuple[dict[str,float], dict[str,float]]` (per-channel cap; lo = max(floor, baseline*(1-cap)); hi = min(max_share*budget, baseline*(1+cap)); channels missing from `cap_pct` are uncapped); `caps_from_uncertainty(rel_band_width: dict[str,float], default: float = 0.20, tight: float = 0.10, threshold: float = 0.5) -> dict[str,float]`; `round_to_dollars(x: dict[str,float], budget: int) -> dict[str,int]` (largest remainder).
- Method: bisection on λ (marginal ROI); per channel, `x(λ)` by bisection on `marginal_roi`, clipped to `[lo, hi]`; `saturated = lam < 1/margin`; `profit = margin*revenue - sum(x)`.

- [ ] **Step 1: Tests.** `test_equal_marginal_roi_for_unclipped`: unclipped channels' marginal ROI agree within 1e-3 relative. `test_beats_even_split` on `TRUE_PARAMS`. `test_respects_bounds` with floors ctv/tiktok = 0.10×18,750. `test_infeasible_floors_raise`: floors summing to 120% of budget → `InfeasibleError`. `test_infeasible_caps_raise`: highs summing below budget → `InfeasibleError`. `test_saturated_flag`: budget 5,000,000 weekly → `saturated is True` and `sum(x) == budget` within 1e-6. `test_margin_sets_break_even`: same allocation at margin 0.65 vs 1.0 differs only in `saturated`/`profit` for a budget whose `lam` lies between 1.0 and 1/0.65; `margin=0` or `1.2` raises `ValueError`. `test_per_channel_caps`: with `baseline` = round-1 allocation and `cap_pct={"meta":0.10, others 0.20}`, every channel stays within its own cap. `test_caps_from_uncertainty`: width 0.6 → 0.10, width 0.3 → 0.20. `test_rounding_sums_exactly`: for 50 random budgets, `sum(round_to_dollars(x, B).values()) == B`.
- [ ] **Step 2:** Run `pytest tests/test_optimize.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement per Interfaces.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `feat: equal-marginal-ROI optimizer`.

### Task 5: Evaluation

**Files:** Create `src/mediamix/evaluate.py`, `tests/test_evaluate.py`.

**Interfaces:**
- Consumes: Tasks 1–4.
- Produces: `parameter_recovery(fit: FitResult, true: dict[str,ChannelParams] = TRUE_PARAMS, weekly_budget: float = 18750) -> dict[str, dict[str,float]]` (per channel `sat_spend_rel_err`, `marginal_roi_rel_err` at even split, plus `platform_roas_rel_err` computed by caller data); `holdout_mape(data: Dataset, holdout_weeks: int = 4) -> tuple[float, float]` (model, naive trailing-4-week-mean); `backtest(fit: FitResult, data: Dataset, weekly_budget: float = 18750) -> dict[str,float]` with keys `optimized`, `even`, `last_month`, `lift_vs_even_pct`, all revenues evaluated under `TRUE_PARAMS`; `last_month` = mean spend of final 4 history weeks per channel, rescaled to the budget.

- [ ] **Step 1: Tests** (seed 7, 52 weeks): `test_recovery_median_error`: median `sat_spend_rel_err` across channels < 0.30. `test_model_beats_naive_holdout`: model MAPE < naive MAPE. `test_backtest_ordering`: `optimized >= even` and `optimized >= last_month` under truth.
- [ ] **Step 2:** Run `pytest tests/test_evaluate.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement. If thresholds fail, tune simulator identifiability first; do not loosen thresholds without telling the user.
- [ ] **Step 4:** Run. Expected: PASS.
- [ ] **Step 5:** Commit `feat: evaluation metrics`.

### Task 6: Bundle export

**Files:** Create `src/mediamix/export.py`, `scripts/build_bundle.py`, `tests/test_export.py`; generate `web/bundle.json`.

**Interfaces:**
- Consumes: Tasks 1–5.
- Produces: `build_bundle(seed: int = 7, margin: float = 0.65) -> dict` with keys: `meta{channels, budget_weekly, flight_weeks, awareness_floor_share, shift_cap_default, shift_cap_tight, margin}`; `rounds[2]`, each `{round, fit{ch:{vmax,k,s,theta}}, baseline, saturation_spend{ch}, marginal_roi_even{ch}, curves{ch:[{x,y,lo,hi}]} (41 points, x from 0 to 2×budget_weekly), allocation{ch:int}, even_allocation{ch:int}, revenue_optimized, revenue_even, lift_pct, profit_optimized, profit_even, profit_lift_pct, caps{ch}, saturated, platform_roas{ch}, incremental_roi{ch}, overcredit_ratio{ch}, geo_test_channels[]}`; `eval{recovery, holdout{model,naive}, backtest}`; `grid[{budget_weekly, allocation, revenue}]` for budget multipliers 0.5–1.5 step 0.1 (no locks).
- Round 2: history + 2 new weeks simulated at round-1 allocation with `start_week=52`; allocation bounded with `caps_from_uncertainty` (using `rel_band_width` at the round-1 allocation) vs round 1; `caps` in the round records the per-channel values used (round 1 `caps` is empty). `overcredit_ratio = platform_roas / incremental_roi`. `geo_test_channels` = identified channels whose band width at the round-1 allocation exceeds 50% of the point estimate.

- [ ] **Step 1: Tests.** `test_bundle_schema`: required keys present, 2 rounds, 5 channels, 41 curve points. `test_allocations_sum_to_budget`: each round's `allocation` sums to 18,750. `test_round2_respects_cap`: every channel within its own `caps` value of round 1 (plus $1 rounding), with caps only 0.20 or 0.10. `test_geo_test_matches_tight_caps`: `geo_test_channels` equals the channels with cap 0.10. `test_profit_fields`: `profit_optimized >= profit_even` and `profit_lift_pct` present. `test_headline_positive`: round 1 `lift_pct > 0`. `test_overcredit_flags_search`: round 1 `overcredit_ratio["search"]` > 1.5.
- [ ] **Step 2:** Run `pytest tests/test_export.py -v`. Expected: FAIL.
- [ ] **Step 3:** Implement; `scripts/build_bundle.py` writes `web/bundle.json`.
- [ ] **Step 4:** Run `pytest -q` (all) and `.venv/bin/python scripts/build_bundle.py`. Expected: all PASS; file written.
- [ ] **Step 5:** Commit `feat: bundle export and web/bundle.json`.

### Task 7: JS optimizer parity

**Files:** Create `web/optimizer.js`, `web/optimizer.test.js`, `scripts/make_fixtures.py`, `tests/fixtures/optimizer_cases.json`.

**Interfaces:**
- Consumes: Python `allocate`.
- Produces: `export function steadyResponse(x, p)`, `export function marginalRoi(x, p)`, `export function allocate(params, budget, lo, hi)` returning `{x, marginalRoi, lam, revenue, saturated}`; throws `Error("infeasible")` on infeasible bounds. Same bisection algorithm as Task 4.

- [ ] **Step 1:** `scripts/make_fixtures.py` writes ≥6 cases (budget multipliers, a floor case, a lock case, a saturated case) using Round 1 fitted params. Test `parity with python` asserts JS `x` equals fixture within 1e-3 relative and `saturated` equal; `infeasible throws`.
- [ ] **Step 2:** Run `node --test web/`. Expected: FAIL.
- [ ] **Step 3:** Implement `web/optimizer.js`.
- [ ] **Step 4:** Run `node --test web/`. Expected: PASS.
- [ ] **Step 5:** Commit `feat: JS optimizer with Python parity tests`.

### Task 8: Base44 dashboard (manual build, acceptance-checked)

**Files:** Base44 app; source of truth `web/bundle.json` and `web/optimizer.js` pasted/uploaded as app assets.

**Interfaces:** Consumes `bundle.json` schema (Task 6) and `allocate` (Task 7). Base44 backend and chart-library limits are unverified: first confirm it can hold a static JSON asset and run the JS module; if not, use `bundle.grid` for the slider.

- [ ] **Step 1:** Build screens: Brief input; Dashboard with (a) headline "Reallocating at the same spend lifts projected revenue by $X (+Y%)" from `rounds[0]`, (b) five response curves with band and a spend dot, "Optimize" animating dots to the optimized allocation, (c) total-budget slider, gross-margin input (prefilled from the brief's stated margin, else 0.65), and per-channel min and max share controls recomputing live via `allocate` (profit and `saturated` update with margin), showing the infeasible case as an inline message, (d) truth-check table `platform_roas` vs `incremental_roi` with a red "over-credited N×" flag where `overcredit_ratio > 1.5`, (e) plan table (weekly × 8), (f) "Advance 2 weeks" button switching to `rounds[1]` with the capped shift and `geo_test_channels` note, (g) eval panel from `eval`, labelled "synthetic data".
- [ ] **Step 2: Verify.** Open the app and check: headline matches `bundle.rounds[0].lift_pct`; slider to 150% shows `saturated` message; locking `meta` at 60% and `ctv` at 60% shows the infeasible message; "Advance 2 weeks" shows no channel moved more than its `caps` value (20%, or 10% for geo-test channels); search shows a red flag.
- [ ] **Step 3:** Commit exported app notes or screenshots to `docs/demo-assets/` as available.

### Task 9: Oasis agents, room and approval gate

**Files:** Create `oasis/agents/{planner,buyer,seller,analyst}.md` (system prompts), `oasis/skills/{guardrails,rate-cards,engine-bundle}.md`, `oasis/SETUP.md`.

**Interfaces:** Oasis MCP tools: `create_agent`, `create_room`, `save_workspace_skill`, `assign_workspace_skills`, `set_agent_tool_mode`, `build_workflow`, `list_tool_types`. Connect once with `claude mcp add --scope user --transport http oasis https://mcp.joinoasis.com/mcp`, then `/mcp` → oasis → Authenticate (user runs this; needs browser sign-in).

Pinned content:
- `guardrails`: default 20% shift per channel per cycle, 10% for channels flagged uncertain (recommend a geo test before any larger move); gross margin comes from the brief if stated, else 0.65 and the Planner says so aloud; two-week checkpoint, monthly commit; never state a number not present in the engine bundle message; never send without approval.
- `rate-cards`: ctv seller ask CPM $14.00, floor $10.50; buyer target $11.20, walk-away $12.50; two more sample line items (newsletter, podcast) with similar ask/floor.
- `engine-bundle`: compact summary of `bundle.json` per round (allocation, saturation spend, marginal ROI, overcredit ratio) regenerated by `scripts/build_bundle.py`.
- Planner: if the brief lacks a budget or a goal, ask exactly one clarifying question and stop (Review Focus 5). If the brief states a gross margin, use it; otherwise say "assuming 65% gross margin" in the reply. Margin changes only profit and the saturated flag, so the Round 1 allocation numbers stay those in the bundle.
- Buyer: its send/IO tool mode is "ask". Check `list_tool_types` for an email toolkit; if none is connected, the "send" step is a message the human must reply "approve" to.

- [ ] **Step 1:** Write the four prompts and three skills per the pinned content.
- [ ] **Step 2:** Via Oasis MCP create the four agents, one private room with them and the user, save and assign skills, set the Buyer's send tool to "ask", build the two-week workflow (Analyst step then human approval), and set a per-agent `budget_amount_usd` cap. Record the steps and IDs-free results in `oasis/SETUP.md`.
- [ ] **Step 3: Verify in the room.** (a) Post "Q1 launch, $150K, DTC skincare, awareness + sales, US": Planner replies with the Round 1 allocation, matching `bundle.rounds[0].allocation` exactly. (b) Post "Plan a launch for skincare" (no budget): Planner asks exactly one question and gives no allocation. (c) Ask Buyer to negotiate ctv: it reaches a deal CPM between $10.50 and $12.50 within 4 exchanges and stops at the approval prompt without sending. (d) Say "Advance 2 weeks": Analyst proposes a shift matching `rounds[1].allocation` and names `overcredit` channels.
- [ ] **Step 4:** Commit `docs: oasis agent configs and setup`.

### Task 10: Demo script and rehearsal

**Files:** Create `docs/demo-script.md`.

- [ ] **Step 1:** Write the 3-minute script in this order: brief → headline → curves/slider/lock → negotiation + approval → truth check → "Advance 2 weeks"; with one spoken line stating the model proves the method on synthetic data and that geo/lift tests are the real-world validation. Add failure fallbacks: recorded negotiation run, precomputed `grid` sliders if the JS optimizer fails, side-by-side room if Base44 cannot embed it.
- [ ] **Step 2: Rehearse twice end to end** with a timer. Expected: under 3:30 each; every number spoken matches the dashboard.
- [ ] **Step 3:** Commit `docs: demo script`.

---

## Self-Review

- **Spec coverage:** brief→plan (T8, T9), curves/saturation/marginal ROI (T1–T3), optimizer with floors/locks/cap (T4), headline and evaluation (T5, T6, T8), negotiation and approval (T9), truth check (T6, T8), two-week advance (T6, T8, T9), fallbacks and the honesty statement (T10). The stretch goals (live Base44→Oasis connection, CSV upload) are intentionally not planned.
- **Unplanned by design:** real email sending, ad-platform connectors.
- **Type consistency:** `ChannelParams`, `Dataset`, `FitResult`, `Allocation`, and `allocate` signatures match across T1–T7 and the JS port.
- **Known risks:** fit identifiability with 52 weeks and 11+ free parameters (T3, T5 note says to tune the simulator, not the thresholds); Base44 limits (T8); Oasis tool types (T9).
