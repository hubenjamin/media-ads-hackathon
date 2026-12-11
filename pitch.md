# Pitch points: Agents Buy Media

## 1. Business: who pays, how much, how to reach them
- **Who pays:** the growth or performance lead at a DTC brand spending $30K–$300K a month across Meta, Google and TikTok, with no in-house data scientist. Secondary buyer: a planner at a small agency.
- **How much (hypothesis, not sourced):** $500–$2,000 a month. That sits above reporting tools ($200–$500 a month) and far below agency retainers (up to $25K a month) or consulting MMM (£80K–£150K per brand). Say "hypothesis" out loud.
- **How to reach them:** r/PPC, r/AskMarketing and r/FacebookAds (where the pain quotes came from), DTC founder communities, and agency partnerships. Do not claim traction we do not have.
- **The pain, in their words:** "they're constantly guessing where to put it", "almost none are looking at cross-channel performance and reallocating based on marginal returns", MMM "needs data scientists" (see `report.md`).

## 2. Uniqueness: why it could not exist last year
- Agentic media buying only became real in 2026: Concord raised a seed round (June), Amazon launched an Ads Agent (September), and IAB Tech Lab's AAMP and AdCP standards are in pilot.
- Existing agents focus on execution (Concord) or plan from industry benchmarks (MediaPlan.ca). Neither grounds the plan in the brand's own response curves.
- What is new here is the split: models handle language, negotiation and explanation, while deterministic code owns every number and enforces the limits (seller floor, buyer walk-away, shift caps). That is only reliable with current tool-using models.
- Positioning: an independent cross-channel referee. We do not claim to beat Meta or Google inside their own platforms.

## 3. Design: could a stranger get it without us narrating?
- **Works:** one page, one Run demo button, a human Approve gate, "synthetic data" stated up front, and honest limits shown (wide bands, ground-truth column, evaluation panel).
- **Fixed before stage:** a "How to read this" caption under the title, a single Advance button (the panel's), and a corrected subtitle ("response curves").
- **Still dense:** the dashboard has a lot on screen. Walk the eye in order: headline, curves, plan table, truth check.

## 4. Execution: does it work live, on stage, right now?
- **Verified:** a full live run end to end (plan, negotiation to a deal, approval, Analyst cap check); offline replay of the whole flow in 0.6 seconds; 92 Python and 27 JS tests passing.
- **Safety net:** automatic fallback to a recorded run with a visible "Replaying recorded run" badge; a 45-second API timeout and a circuit breaker so a dead network cannot stall the demo.
- **Not verified:** a normal-browser click-through by us beyond one run. Do two timed rehearsals, one with the network broken.
- **Known risks:** negotiation wording and outcome vary on each live run; saturation points are not reliably recovered (the demo says so and shows curves with bands instead).

## Honest numbers to use (synthetic data, tuned simulator)
- Headline lift +4.2% on channel revenue (+2.9% of total revenue, +5.5% profit) versus an even split.
- Forecast error 1.6% versus 5.4% for a naive baseline.
- Beat the even split on 8 of 10 simulated brands (median +4.3%, worst −5.4%). Call it a method check, not a benchmark.
