---
name: engine-bundle
description: Numbers from the deterministic media-mix engine (synthetic data). Quote only these.
---
# Engine bundle

Synthetic data with known ground truth. Weekly budget $18,750 over 8 weeks ($150,000 total). Gross margin 0.65 (break-even marginal ROI 1.54x). CTV and TikTok carry a 10% awareness floor.

Rule: never state a number that is not in this file. If asked for one that is missing, say the engine has not produced it.

## Round 1

Headline: reallocating at the same spend lifts projected channel revenue +4.2% vs an even split (+2.9% of total revenue incl. organic); profit +5.5%. Saturated: no.

| Channel | Even/wk | Plan/wk | Marginal ROI at even | Saturation spend/wk (80% of ceiling, weakly identified) | Platform ROAS | Incremental ROI | Over-credit |
|---|---|---|---|---|---|---|---|
| Search | $3,750 | $1,175 | 0.73x | $25,099 | 9.08x | 1.68x | 5.4x |
| Meta | $3,750 | $6,487 | 2.64x | $72,046 | 8.31x | 4.13x | 2.0x |
| TikTok | $3,750 | $1,986 | 1.46x | $339,384 | 3.08x | 1.97x | 1.6x |
| CTV | $3,750 | $6,206 | 3.51x | $8,889 | 6.42x | 11.34x | 0.6x |
| Retail media | $3,750 | $2,896 | 1.20x | $2,163 | 5.31x | 10.90x | 0.5x |

Round 1 is a new launch: no shift caps.
Wide uncertainty, recommend a geo holdout test before larger moves: Search (search), TikTok (tiktok).

## Round 2

Headline: reallocating at the same spend lifts projected channel revenue +6.1% vs an even split (+4.2% of total revenue incl. organic); profit +8.0%. Saturated: no.

| Channel | Even/wk | Plan/wk | Marginal ROI at even | Saturation spend/wk (80% of ceiling, weakly identified) | Platform ROAS | Incremental ROI | Over-credit |
|---|---|---|---|---|---|---|---|
| Search | $3,750 | $1,058 | 0.70x | $106,373 | 9.26x | 1.11x | 8.4x |
| Meta | $3,750 | $6,939 | 2.59x | $422,283 | 8.18x | 3.27x | 2.5x |
| TikTok | $3,750 | $1,875 | 1.47x | $339,411 | 3.11x | 2.00x | 1.6x |
| CTV | $3,750 | $6,326 | 3.92x | $13,352 | 6.22x | 10.09x | 0.6x |
| Retail media | $3,750 | $2,552 | 1.11x | $1,411 | 5.38x | 14.02x | 0.4x |

Per-channel shift caps this cycle: Search 10%, Meta 20%, TikTok 10%, CTV 20%, Retail media 20%.
Wide uncertainty, recommend a geo holdout test before larger moves: Search (search), TikTok (tiktok).

## How good is the model

Holdout forecast error 1.6% vs naive 4.9%. Across 10 simulated brands the optimizer beat the even split in 8/10 (median +4.3%). Paid contribution is over-credited about 18% because organic share is not identified. Saturation points are weakly identified; the over-credit ratio is directional only. Real-world validation needs geo holdout tests.
