# Madison Avenue hackathon (Fri Dec 11, 2026) — customer-research prep
Track: "Agents Buy Media: AI agents that plan, negotiate and buy media from a single brief."
Researched Dec 9, 2026. Reddit post bodies were read directly (WebFetch, or the PullPush archive). No comments were used, because the comment archives returned 429. All Reddit "Xmo ago" ages are approximate.

## 1. Pain-point quotes (12, all read on the page)

### A. Planning / budget allocation across channels
1. r/PPC, Aug 2025 — "They usually have $1–2K/month to spend, but they're constantly guessing where to put it." Also in the same post: "Or just go with gut + spreadsheets?"
   https://www.reddit.com/r/PPC/comments/1mjwr74/how_do_you_decide_where_to_put_your_ad_budget/
2. r/AskMarketing, Feb 2026 (researcher looking at small businesses spending $2K–$15K/month) — "most don't decide analytically at all. They either go all-in on one platform because that's what they know, or they split it 50/50 because why not. Almost none are looking at cross-channel performance and reallocating based on marginal returns."
   https://www.reddit.com/r/AskMarketing/comments/1qznh90/anyone_here_manage_ads_for_small_local_businesses/
3. r/FacebookAds, ~Dec 2026 (in-house performance marketer at a large DTC subscription brand, ~$1.8M/month across Meta/Google/Bing/AppLovin) — "we as a perfomance team (literally me, my boss, and the VP of Marketing) have never been able to agree on the right approach to managing budgets between campaigns throughout the week." [sic "perfomance"]
   https://www.reddit.com/r/FacebookAds/comments/1yerpdg/how_do_yall_manage_your_campaignad_set_budgets_at/
4. r/marketing, Mar 2026 (agency planner) — "But the amount of spreadsheet for each campaign/quarter/year/client was insane - version control and approvals - beyond human comprehension. Checking if the plan is actually executed takes hours and lots of patience…" and "Is there obscure software that does the job and doesn't bill you five-to-six figures?"
   https://www.reddit.com/r/marketing/comments/1s3azd9/how_do_you_plan_media_and_dont_go_mad/

### B. Execution / buying / trafficking
5. r/adops, Oct 2024 (slightly before 2025; agency media buyer) — "most of my work has turned into just trafficking ads. The entire day revolves around copying data from the trafficking sheet onto Meta / DCM. It's mind-numbing."
   https://www.reddit.com/r/adops/comments/1gbcamm/what_are_other_buyers_using_to_traffic_ads/

### C. Negotiation / direct IO
6. r/programmatic, Jan 2026 (buyer, $100K–$180K previously committed to one publisher) — "the publisher rep had pushbacked aggressively—threatening to blacklist our seat and advertiser." [sic]
   https://www.reddit.com/r/programmatic/comments/1qqq0xc/publisher_blocking_me
7. IAB Australia (industry body), Dec 8, 2026 — "Today, even after so many years of programmatic evolution, these campaigns are still largely managed by people via a brief, a plan, a few dozen emails, a negotiation, a sign-off and someone keying it into a system."
   https://www.iabaustralia.com.au/guideline/one-impression-many-paths/
   (UK vendor op-ed, New Digital Age, Dec 2025: Avid survey says 90% of agency respondents say inconsistent publisher processes slow them down and 80% say manual workflows limit quality. The survey is vendor-run, so treat it as indicative. https://newdigitalage.co/publishing/the-fragmented-market-and-manual-workflows-that-are-killing-direct-io-media-partnerships/)

### D. Reporting
8. r/DigitalMarketing, Jan 2026 — "Currently checking 3 separate dashboards every morning: Meta Ads Manager, Google Ads, TikTok Ads Manager. Then manually logging key metrics in Sheets to track trends." and "The 'pro' solutions (Supermetrics, Triple Whale, etc.) are $200-500/mo which feels insane for <$50k/mo ad spend."
   https://www.reddit.com/r/DigitalMarketing/comments/1q8ybps/how_do_you_consolidate_metagoogletiktok_reporting
9. r/adops, ~Oct 2026 (publisher) — "my team manually compiling hundreds of monthly reports, pulling data from several different platforms (GAM, ESP (Omeda), StackAdapt, Meta, YT, etc.)…" and "Any somewhat out-of-the-box solutions that might fit the bill without costing $50k+/year?"
   https://www.reddit.com/r/adops/comments/1wvfdwe/reporting_for_clients/

### E. Measurement (MMM) — her edge
10. r/PPC, Feb 2025 — "I've seen teams drop millions into a single channel just because one of these methods suggested it was performing well, without cross-validating or considering the bigger picture." TLDR: "In my experience, MMM often creates more confusion than clarity."
    https://www.reddit.com/r/PPC/comments/1iogsgi/mmm_in_practice_living_up_to_the_hype/
11. r/marketing, ~2y ago — "Is MMM at all feasible for small(er) businesses? Looks pretty darn expensive when a lot of small orgs don't even have a proper CRM."
    https://www.reddit.com/r/marketing/comments/1er33nl/what_the_frick_does_mmm_actually_look_like_in/
12. r/AskMarketing, Mar 2026 — "I see 2 types of Marketing Mix Modeling (MMM) tools: big, expensive services run by consulting companies, and open-source tools that can be used by in-house teams (requiring data scientists, etc.)."
    https://www.reddit.com/r/AskMarketing/comments/1rrofx6/are_there_any_marketing_mix_modeling_tools_for

Bonus (platform black box): r/PPC, Feb 2025 — "Zero transparency… Over-reliance on Google's AI - It optimizes for spend, not necessarily profitability… Fake ROAS hype - PMax takes credit for conversions that it didn't really drive."
   https://www.reddit.com/r/PPC/comments/1ihht85/googles_2025_pmax_updates_are_they_actually/

## 2. Tools and costs

| Tool | Who uses it | Price (source) | Where it falls short |
|---|---|---|---|
| The Trade Desk | Agencies and large brands, programmatic / CTV | Take rate ~21.6% of 2025 gross spend (implied by its 10-K, per adsovereign.com, Oct 2026) | Expensive, enterprise-oriented; no planning/MMM layer for small brands |
| Google DV360 | Agencies, programmatic / YouTube / CTV | No direct Google access. Own seat via reseller: ~$2–5K media/month + seat fee; managed partner ~$10K/campaign (BrandBid reseller, Oct 2026) | Needs a trained trader; fee not published |
| Amazon DSP (now inside "Amazon Ads Agent", Sept 2026) | Brands/agencies wanting Amazon shopping data and Prime Video | Tech fee = % of media (undisclosed); managed service typically $50K min (mediaplanningtool.com, citing Amazon, Nov 2026) | Walled garden; opaque fees |
| Meta Advantage+ / Google Performance Max | Almost every SMB–DTC brand | No software fee, just media | Optimize inside one platform; PMax called out for "zero transparency" and "optimizes for spend" (quote above) |
| Agency / spreadsheet workflow | Small–mid brands, agencies | Agency: flat $1.5K–$25K/month or 5–25% of spend (14 published rate cards, theremarkableagency.com, Nov 2026) | Version control, approvals, manual copy-paste (quotes 4, 5) |
| Reporting connectors (Supermetrics, Triple Whale) | DTC / marketers | Reddit poster says $200–500/mo; Triple Whale Foundation from $219/mo (Shopify listing via podvector, third-party); Supermetrics Starter ~$59/mo (third-party, sources conflict) | Reporting only; doesn't decide allocation |
| Google Meridian (open source) + Scenario Planner (no-code, Feb 2026); agentic upgrades Sept 2026 | Data science teams, larger brands | Free (open source) | Needs Python/Bayesian skills and data prep; Google itself cites HBR: nearly 40% of marketers struggle to connect MMM outputs to decisions |
| Meta Robyn (open source, R) | Data science teams | Free | Same: needs analysts and R |
| Recast (Bayesian MMM; GeoLift) | Mid-market/enterprise DTC | MMM: custom; third-party estimate ~$1.5K–$4K/mo (Eightx, Jun 2026, unverified). GeoLift $100/mo or $1,000/yr per seat (Recast docs) | Traditional MMM from consultancies £80K–£150K per brand/market (Rix Digital, Feb 2026); SaaS MMM mid-market DTC ~$30K–$80K/yr (Eightx) |
| Haus (geo experiments + Causal MMM) | Shopify DTC → enterprise | No public price, quote only (haus.io/pricing); MMM only in Plus/Enterprise tiers | Experiment-heavy, needs strategist |
| AI agent startups/platforms 2026: Concord ($3M seed, Jun 2026), MediaPlan.ca, Apostra, PubMatic AgenticOS, TTD Koa Agents, Yahoo DSP agents, Amazon Ads Agent | Agencies (Concord: WPP/Havas footprint), planners | Concord: not public. MediaPlan.ca: Free / Pro $49 CAD/mo | Concord focuses on execution (brief→live campaigns, pacing). MediaPlan drafts plans from industry benchmarks, not the brand's own response curves. Neither is measurement-grounded. Standards (IAB Tech Lab AAMP, AdCP) are still in pilots |

## 3. Target user and who pays

**Primary: Head of Growth / performance marketing lead at a DTC/e-com brand, ~$10M–$50M revenue, $30K–$300K/month ad spend across Meta + Google + TikTok (+ emerging CTV), no in-house data scientist.**
- Pains: can't agree on / justify cross-channel split (quotes 2, 3); dashboard hopping (8); MMM seen as too expensive / needs data scientists (11, 12).
- Pays today: agency $1.5K–$25K/mo or 5–25% of spend; reporting tools ~$200–500/mo; MMM $18K–$80K+/yr.
- Who would pay: the growth lead / CMO (budget owner). Hypothesis price: **~$500–$2,000/month SaaS**, i.e. above reporting tools and far below agency retainers or MMM contracts. (My estimate, not sourced.)
- Supporting threshold: Eightx says practical MMM floor is ~$20M+ revenue and $3–5M annual media spend, 18–24 months weekly data → gap for smaller brands = Grace's opportunity.

**Secondary: media planner/buyer at a small–mid agency (plans from $5K to a few hundred thousand)**. Pain: spreadsheet/version/trafficking chaos (quotes 4, 5), IO/negotiation by email (7). Pays: agency ops budget; planners say enterprise tools cost five-to-six figures (quote 4).

## 4. Product angles for a one-day Base44 prototype (uses MMM strength)

Base44 built-ins include InvokeLLM, SendEmail, file upload/extraction, Google Sheets connector (docs.base44.com) → enough for brief parsing, plan generation, and email drafts. Response-curve math can be done with simple formulas or precomputed curves.

**Angle 1 — Brief-to-Media-Plan Agent with MMM response curves**
Pitch: Turn one brief into a cross-channel budget split grounded in diminishing-returns response curves, not gut feel or platform ROAS.
Demo: (1) Paste brief: "Q1 launch, $150K, DTC skincare, awareness + sales, US". (2) Agent extracts goal/budget/audience/constraints. (3) Upload historical weekly spend & revenue CSV (or use sample data). (4) Show per-channel response curves (adstock + saturation, e.g. Hill curve) fitted simply. (5) Optimizer allocates budget to maximize incremental revenue; compare vs "even split" and "last-month split"; show marginal ROI per channel. (6) Output a media plan table + short rationale + confidence notes.

**Angle 2 — Plan → Insertion Orders + Negotiation Emails Agent**
Pitch: After the plan is approved, an agent drafts IO line items per publisher and negotiation emails with target/walk-away CPMs, with a human-approval stamp.
Demo: (1) From approved plan, list line items for direct/publisher buys (e.g., newsletter, CTV, podcast). (2) Rate-card benchmark table (sample). (3) Generate IO draft (dates, flight, CPM, impressions, KPI). (4) Draft negotiation email: ask for added value / lower CPM citing benchmarks. (5) "Approve" button → SendEmail; log negotiation status (sent / counteroffer / agreed). Aligns with IAB "agents haggle, humans approve".

**Angle 3 — Measurement-Truth Check: platform-reported vs incremental**
Pitch: Reconcile Meta/Google/TikTok self-reported ROAS with MMM-estimated incremental contribution, and recommend reallocation with uncertainty.
Demo: (1) Upload platform exports + Shopify revenue. (2) Side-by-side: platform ROAS vs MMM incremental ROI per channel. (3) Flag "over-credited" channels. (4) Recommend next month's budget shift + suggested geo incrementality test to validate. (5) Weekly one-page report replacing dashboard hopping.

Recommendation: build Angle 1 as core, add Angle 2 as the "buy/negotiate" step so it matches the track wording ("plan, negotiate and buy"), and show Angle 3 as the measurement credibility layer.

Unverified items: Recast $/mo estimate, Supermetrics price (conflicting third-party), Triple Whale price (third-party), target-user SaaS price hypothesis, Avid survey (vendor-run).
