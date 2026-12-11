# Demo script (about 3 minutes)

All numbers below come from `web/bundle.json` (seed 7); regenerate this file's numbers if the bundle changes. Data is synthetic. Say so in the first ten seconds.

Setup before you start: dashboard open (`python3 -m http.server -d web 8000`), Oasis room open side by side, brief pasted and ready.

| Time | Do | Say |
|---|---|---|
| 0:00 | Paste the brief in the Oasis room: "Q1 launch, $150K, DTC skincare, awareness + sales, US". | "One brief, one sentence. The Planner agent turns it into a plan. It assumes 65% gross margin because the brief did not say." |
| 0:20 | Point at the headline on the dashboard. | "Same 150,000 dollars, reallocated: projected channel revenue +4.2%, profit +5.5%. The weekly plan: Search $1,175, Meta $6,487, TikTok $1,986, CTV $6,206, Retail media $2,896." |
| 0:45 | Click Optimize. Dots slide to their optimized spend. Drag the budget slider to 150%, then set Meta min 60% and CTV min 60%. **Then clear both locks and put the slider back to 100%** (otherwise Advance 2 weeks is infeasible). | "Each dot is a channel's spend on its fitted response curve; the band is uncertainty. Equal marginal return is the rule. At 150% it still allocates; two incompatible locks and it refuses instead of guessing." |
| 1:15 | In Oasis: ask the Buyer to negotiate the CTV line. Show the exchange, then the approval stop. | "Buyer and Seller negotiate from a rate card: ask $14.00, floor $10.50, our walk-away $12.50. It lands between and then stops. Nothing is sent until a human says approve." Type "approve". |
| 1:55 | Show the truth-check table. | "Platform-reported ROAS against model-estimated incremental ROI. Search is the most over-credited channel. The exact ratios are noisy on a year of data and can be wrong for single channels, so the table shows the synthetic ground truth next to them. The platforms grade their own homework." |
| 2:20 | Click Advance 2 weeks; point at the shift and the geo-test note. | "Two weeks later the model refits and proposes a capped shift, never more than 20% per channel, 10% where the curve is uncertain: Search $1,175→$1,058, Meta $6,487→$6,939, TikTok $1,986→$1,875, CTV $6,206→$6,326, Retail media $2,896→$2,552. Where the band is wide (Search, TikTok) it asks for a geo holdout test first." |
| 2:45 | Point at the evaluation panel. | "Honest scorecard on synthetic data: forecast error 1.6% against 4.9% naive, and across 10 simulated brands it beat an even split 8 times out of 10, median +4.3%. Worst seed was -5.4%, and we tuned this simulator ourselves, so it is a method check, not a benchmark. Saturation points are not reliably identified from a year of data (median error 203%), so we show curves with bands, not point estimates; real validation is geo tests. This is an independent cross-channel referee, not a better model than Meta's or Google's inside their own platforms." |

## If something breaks
- **Oasis agents are slow or fail:** show a pre-recorded negotiation (record one rehearsal run in the room first) and keep the approval step live.
- **Optimizer fails in the app:** use the precomputed `bundle.grid` for the budget slider (50-150%).
- **Dashboard cannot load in Base44:** run `web/index.html` locally; it is the reference implementation.
- **Asked "why not just use PMax / Advantage+?":** they optimize inside one platform and grade themselves; this view is across channels and tells you where to test.

## Rehearsal checklist
- Run the table twice with a timer; target under 3:30.
- Every number spoken matches the dashboard (they are generated from the same bundle).
- The 150% slider, the infeasible-lock message, and the approval stop each work on the first try.
