# Market Research Methods, Query Cookbook, and Validation Scripts

Tactical playbooks for executing Tier 1, Tier 2, and Tier 3 research without falling into marketing copy, SEO report-mill spam, or confirmation bias.

## Contents
- [1. Search Query Cookbook](#1-search-query-cookbook)
- [2. Filtering SEO Market-Report Mills](#2-filtering-seo-market-report-mills)
- [3. Jobs-to-be-Done (JTBD) and Four Forces Audit](#3-jobs-to-be-done-jtbd-and-four-forces-audit)
- [4. Five-Pillar Competitive Teardown and Positioning Wedge](#4-five-pillar-competitive-teardown-and-positioning-wedge)
- [5. Bottom-Up Market Sizing Protocol](#5-bottom-up-market-sizing-protocol)
- [6. Debiasing Techniques](#6-debiasing-techniques)
- [7. Primary Validation Scripts (What Desk Research Cannot Prove)](#7-primary-validation-scripts-what-desk-research-cannot-prove)

## 1. Search Query Cookbook

Adapt these query templates to gather Tier 1 empirical signals quickly:

### Voice of Customer (VoC) and real pain signals
- **Unfiltered competitor complaints**:
  - `site:reddit.com "<competitor>" ("alternative" OR "switched from" OR "stopped using" OR "frustrated" OR "pricing")`
  - `site:news.ycombinator.com "<competitor>" ("alternative" OR "replaced" OR "too expensive" OR "broken")`
  - `"<competitor>" reviews site:g2.com OR site:capterra.com OR site:trustpilot.com` (focus on **2-star and 3-star reviews**, which surface concrete workflow gaps more often than 1-star billing rants or 5-star praise)
- **Category workaround discovery** (finding people already hacking solutions together):
  - `site:reddit.com "<problem>" ("spreadsheet" OR "script" OR "manual" OR "cron" OR "hacky" OR "workaround")`
  - `site:news.ycombinator.com "Ask HN" "<problem>"`
  - `site:github.com "<problem>" OR "<competitor>" is:issue is:open` (sort by reactions or comments to see chronic unfixed gaps and neglected feature requests)
- **Pricing and billing revolts**:
  - `"<competitor>" ("price hike" OR "pricing change" OR "enforced" OR "paywall" OR "metered" OR "cancel")`
  - Check historical snapshots on `web.archive.org` for `<competitor>/pricing` over the past 12 to 24 months to see packaging shifts and recent price increases.

### Demand, traction, and roadmap proxies
- **Developer and OSS ecosystems**: GitHub repository stars, commit frequency over the last 90 days, contributor count, median open issue age, release frequency, npm/PyPI/crates.io/Docker Hub download trends.
- **App and plugin marketplaces**: Chrome Web Store, VS Code Marketplace, Shopify App Store, Atlassian Marketplace, WordPress.org, Apple App Store / Google Play review velocity and recency.
- **Hiring and strategic direction**: Competitor careers pages and job boards (heavy Account Executive hiring signals upmarket enterprise focus, often leaving smaller buyers underserved; growth/PLG engineer hiring signals self-serve expansion).
- **Contrarian and failure signals**:
  - `"<category>" ("shutting down" OR "post-mortem" OR "why we failed" OR "sunset" OR "pivoted away")`
  - `"<competitor>" ("acquired" OR "layoffs" OR "outage" OR "deprecated")`

## 2. Filtering SEO Market-Report Mills

Search results for `"<niche> market size"` are heavily polluted by template-driven paywalled report mills (such as Grand View Research, Mordor Intelligence, Fortune Business Insights, Precedence Research, Market Research Future, Verified Market Research, and similar sites).

### Red flags to reject or downgrade to Tier 4
- The publisher advertises 150-page reports with exact decimal CAGRs for thousands of hyper-obscure micro-niches.
- The preview lists vague "primary interviews and triangulation" without sample sizes, survey dates, or named datasets.
- The site gates a $3,000 to $5,000 PDF behind sales contact forms and floods PR Newswire with templated summaries.

### Free Tier 1 and Tier 2 replacements
- **Company and establishment counts**: US Census Bureau (County Business Patterns / SUSB / Economic Census by NAICS code), Eurostat structural business statistics, UK Companies House, national business registries.
- **Employment and wage benchmarks**: Bureau of Labor Statistics (BLS), FRED (Federal Reserve Economic Data), OECD datasets.
- **Public company comps**: SEC EDGAR (10-K, S-1, 20-F filings and earnings transcripts) for real revenue, gross margin, R&D/S&M spend, and churn/NRR disclosures.
- **Developer and tech counts**: GitHub Octoverse, Stack Overflow Developer Survey, JetBrains Developer Ecosystem Survey, W3Techs, BuiltWith / HTTP Archive.
- **Trade associations**: Industry-specific associations often publish free annual summaries with disclosed survey sizes.

## 3. Jobs-to-be-Done (JTBD) and Four Forces Audit

Test whether users have enough incentive to switch from their current workflow:

1. **Trigger event**: What specific recent event forces a buyer to search for a solution today (compliance deadline, outage, price hike, workflow breakdown, team growth)? Absence of a clear trigger usually signals a low-urgency vitamin.
2. **Push of current situation**: Concrete time lost, money wasted, error rate, or risk in the current workflow.
3. **Pull of new solution**: Specific measurable improvement the proposed product delivers.
4. **Anxiety of new solution**: Setup effort, migration risk, vendor lock-in, security/privacy worry, learning curve, or fear that a solo/indie tool will be abandoned.
5. **Habit and inertia**: Cost of leaving the existing spreadsheet, incumbent suite, or free open-source tool.

**Switch rule**: Adoption happens only when `Push + Pull > Anxiety + Habit`. If Anxiety + Habit dominates, a better product alone will not win without a dramatic onboarding wedge or migration tool.

## 4. Five-Pillar Competitive Teardown and Positioning Wedge

Always include **indirect and substitute alternatives** (spreadsheets, shell scripts, built-in OS/cloud tools, agencies, doing nothing) alongside direct competitors.

### Five teardown pillars
1. **Product reality**: What the tool does today (verified from docs, changelogs, a live trial, and GitHub issues), ignoring landing-page slogans.
2. **VoC strengths and pain points**: Top recurring complaints from 2-3 star reviews, Reddit, HN, and issue trackers, plus any trust gap (high G2 score vs. low Trustpilot score often signals hostile cancellation or billing traps).
3. **Pricing, value metric, and feature gates**: Exact published tiers, billing metric (seat, usage, flat, tier cap), free-tier limits, and what features are gated behind enterprise plans (SSO, audit logs, API access, self-hosting).
4. **Velocity and technical footprint**: Release cadence, open backlog age, tech stack dependencies, open-source vs. proprietary model, and hiring clues.
5. **Distribution and platform risk**: Primary acquisition engine (SEO comparison pages, marketplace, GitHub/community, outbound sales) and exposure to upstream platform owners absorbing the category.

### Positioning synthesis (April Dunford's five components)
After the teardown, fill in these five fields explicitly:
1. **Competitive alternatives**: What target buyers use today if your product does not exist.
2. **Unique capabilities**: Concrete technical or workflow capabilities alternatives lack.
3. **Value delivered**: Measurable outcome those capabilities produce for the buyer.
4. **Best-fit customer segment**: Exact buyers who feel the trigger event most acutely and care most about that value.
5. **Market category**: The mental category that makes the product's value obvious immediately without inventing a confusing new label.

## 5. Bottom-Up Market Sizing Protocol

Follow this exact sequence to produce defensible TAM, SAM, and SOM figures:

1. **Define the ICP strictly**: State concrete filters (role, company size, tech stack, geography, regulatory regime). Avoid vague buckets like "all small businesses" or "all developers."
2. **Count entities from Tier 1/2 sources**: Anchor the base population to verifiable datasets (census NAICS counts, GitHub repos using stack X, active installs of parent platform Y, community sizes).
3. **Anchor ACV / ARPU**: Use verified competitor pricing or willingness-to-pay evidence.
4. **Apply explicit funnel constraints**:
   - **TAM**: All countable entities globally that plausibly need the core job `x` annual revenue per customer.
   - **SAM**: Subset reachable with the planned product scope, language, compliance posture, and platform support.
   - **SOM (12 to 36 months)**: Realistic capture bounded by acquisition channel volume, conversion benchmarks, churn, and team capacity. SOM must match the Year 1 to Year 3 output of the profit-per-period model.
5. **Model Bear / Base / Bull sensitivity**: Present ranges to avoid false-precision point estimates.
6. **Top-down ceiling check**: Compare bottom-up TAM against credible Tier 1/2 industry totals (never Tier 4 mills). If bottom-up exceeds top-down or diverges by >3x, explain why (category definition mismatch, software vs. services, or new-budget creation).

## 6. Debiasing Techniques

### Assumption Mapping (2x2)
List the 5 to 8 beliefs that must be true for the project to succeed and rank them by **Impact if wrong** (High/Low) and **Current evidence** (Strong/Weak). Research and primary validation must target the **High Impact + Weak Evidence** quadrant first.

### Analysis of Competing Hypotheses (ACH)
When market signals have multiple plausible explanations (for example: "Is this niche empty because nobody spotted it, or because 5 startups tried and died from high CAC?"), build a compact matrix:
- Columns: 2 to 4 mutually exclusive hypotheses (`H1`, `H2`, `H3`).
- Rows: Material Tier 1 and Tier 2 evidence items (`E1..En`).
- Score each cell (`+` consistent, `-` inconsistent, `0` neutral).
- Prefer the hypothesis with the **fewest strong contradictions**, not the one with the most cherry-picked confirmations.

### Pre-Mortem
Write 3 concrete failure narratives starting from: "It is 6 to 12 months after launch and the project has fewer than X active paying users (or negative economic profit). Based on our evidence, this happened because..." Tie every failure cause to a concrete mitigation or kill criterion.

## 7. Primary Validation Scripts (What Desk Research Cannot Prove)

Desk research narrows uncertainty, but only real buyers prove willingness to switch and pay. Recommend the lightest test that falsifies the riskiest assumption:

### Mom Test customer discovery (10 to 15 conversations)
Rules: talk about their past workflow instead of pitching your idea; ask for specific recent examples instead of hypothetical future behavior; never ask "would you buy this?"
Five starter questions:
1. "Walk me through the last time you dealt with [problem]. What triggered it?"
2. "How did you handle it that time, step by step?"
3. "What tools, scripts, or people did you pay for or spend time on to make that work?"
4. "What broke or frustrated you most in that process?"
5. "Have you already looked for or tried alternatives? Why did you keep or drop them?"

### Van Westendorp Price Sensitivity Meter (for pricing/WTP uncertainty)
Ask target buyers (not random audiences) four questions after describing the concrete scope clearly:
1. At what price would this be so cheap that you would doubt its quality? (**Too cheap**)
2. At what price would this feel like a bargain / great value? (**Cheap**)
3. At what price does it start feeling expensive, though you would still consider buying? (**Expensive**)
4. At what price is it too expensive to consider at all? (**Too expensive**)

Plot cumulative response curves (aim for 150+ targeted respondents for quantitative confidence, or use smaller directional cohorts for early B2B niches) to locate the **Acceptable Price Range** (between Too Cheap and Too Expensive intersections) and the **Optimal Price Point**.

### Smoke test or concierge pre-sale
- **Landing-page positioning test**: State the April Dunford positioning wedge clearly with a beta waitlist or pre-order CTA, send targeted traffic from the planned acquisition channel, and set a concrete pass threshold before running (for example >=10% targeted visitor-to-waitlist conversion, or >=5 paid pre-orders / letters of intent).
- **Concierge test**: Deliver the output manually for 3 to 5 target users before automating. If buyers will not share real data or pay for the manual outcome, software will not fix the demand problem.
