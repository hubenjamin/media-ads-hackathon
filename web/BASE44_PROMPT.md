# Building the dashboard in Base44

`web/index.html` is a working reference implementation (vanilla JS, no dependencies). Run it locally:

    python3 -m http.server -d web 8000   # then open http://localhost:8000

To rebuild it in Base44, upload these files as app assets and paste the prompt below:
`web/bundle.json` (all data), `web/optimizer.js` (live allocator), `web/dashboard-logic.js` (scenario, truth check, plan table, brief parsing).
Base44's backend/compute limits are unverified; if `optimizer.js` cannot run in the app, use `bundle.grid` (precomputed allocations for 50-150% budget) for the slider.

## Prompt

Build a single-page "Agents Buy Media" dashboard that reads `bundle.json` (synthetic data, say so on the page) and imports `scenario`, `truthCheck`, `planTable`, `parseBrief` from `dashboard-logic.js`.

1. **Brief box**, prefilled "Q1 launch, $150K, DTC skincare, awareness + sales, US". "Plan from brief" runs `parseBrief`: set the budget slider from the budget, set margin from the brief if stated else 0.65 and say "assumed default"; if no budget is found, show a one-line message and do not plan.
2. **Headline card**: "Reallocating at the same spend lifts projected channel revenue +X%", with profit lift at the chosen margin and the total-revenue lift in small text.
3. **Controls**: total-budget slider 50-150%, gross-margin input, per-channel min and max share inputs, an Optimize button, and an "Advance 2 weeks" toggle (round 2 with per-channel shift caps).
4. **Five response-curve charts** (one per channel): fitted curve with the 10-90% band, a grey dot at the even split, an orange dot at the optimized spend. Optimize animates the dot along the curve. Label channels in `round.geo_test_channels` "wide band".
5. **Messages**: a warning when `saturated`; a red message (no plan shown) when `scenario` returns `ok:false`; a geo-test note listing `geo_test_channels`.
6. **Plan table** (weekly and 8-week totals), **truth-check table** (platform ROAS vs incremental ROI, red chip when `flag`; caption "directional only"), and an **evaluation panel** from `bundle.eval` including the 8/10 robustness line and the sentence that saturation points are weakly identified and that the demo does not claim to beat Meta or Google in-platform.

Acceptance checks: headline equals `rounds[0].lift_pct` at defaults; budget 150% gives a plan summing to $28,125/week; meta min 60% plus CTV min 60% shows the infeasible message; Advance 2 weeks moves no channel more than its `caps` value.
