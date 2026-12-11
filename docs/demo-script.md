# Demo script (about 3 minutes)

Run `.venv/bin/python scripts/serve_demo.py`, open http://127.0.0.1:8000, click **Reset**. Data is synthetic: say so in the first ten seconds. Numbers below come from the bundle and the recorded run; a live run may differ slightly in the negotiated CPM.

| Time | Do | Say |
|---|---|---|
| 0:00 | Click **Run demo** (brief is prefilled: "Q1 launch, $150K, DTC skincare, awareness + sales, US"). | "One sentence in. The Planner agent turns it into a plan. The agents explain; deterministic code computes every number. It assumes 65% gross margin because the brief did not say." |
| 0:25 | Dashboard animates. Point at the headline. | "Same $150,000, reallocated: projected channel revenue +4.2%, profit +5.5%. Weekly plan: Search $1,175, Meta $6,487, TikTok $1,986, CTV $6,206, Retail $2,896." |
| 0:45 | Drag the budget slider to 150%, then set Meta min 60% and CTV min 60%. Then **clear the locks and put the slider back to 100%**. | "Each dot is a channel's spend on its fitted response curve; the band is uncertainty. At 150% it still allocates; two incompatible locks and it refuses instead of guessing." |
| 1:15 | Point at the negotiation in the agent panel; the deal card appears and the page waits. | "Buyer and Seller are two Claude agents negotiating CTV from a rate card: ask $14.00, floor $10.50, our walk-away $12.50. Code enforces those limits; the model chooses the words. It lands at about $12.40, roughly 13% more impressions for the same spend, then it stops." Click **Approve**: "Nothing is sent until a human says so." |
| 1:55 | Truth-check table. | "Platform ROAS against our incremental estimate. Search is the most over-credited channel. The exact ratios are noisy, so the table shows the synthetic ground truth beside them. Platforms grade their own homework." |
| 2:20 | Click **Advance 2 weeks**; Analyst message appears; dashboard flips to round 2. | "Two weeks later the model refits and proposes a capped shift: never more than 20% per channel, 10% where the curve is uncertain. The Analyst checks every cap from engine data and asks for geo holdout tests on Search and TikTok first." |
| 2:45 | Evaluation panel. | "Honest scorecard on synthetic data: forecast error 1.6% against 5.4% naive; across 10 simulated brands it beat an even split 8 times, median +4.3%, worst seed -5.4%. We tuned the simulator, so this is a method check, not a benchmark. Saturation points are not reliably identified from a year of data, so we show curves with bands, not point estimates. Real validation is geo tests." |

## If something breaks
- **Live API slow or down:** nothing to do. The panel shows "Replaying recorded run" and the flow completes from `demo/recording.jsonl`. Say "this is a recorded run of the same agents".
- **Agents say something odd:** click **Reset** and run again, or refresh the recording with `scripts/record_demo.py`.
- **Asked "why not PMax / Advantage+?":** they optimize inside one platform and grade themselves; this is a cross-channel view that tells you where to run a test.

## Rehearsal checklist
- Run the table twice with a timer (target under 3:30), once with the network on and once with the API base broken (`ANTHROPIC_API_BASE=http://127.0.0.1:9`) to see the replay.
- Check the amber badge appears in replay mode and not in live mode.
