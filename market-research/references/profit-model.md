# Source-Grounded Profit-per-Period Modeling

Use this playbook whenever modeling expected revenue, costs, cash flow, and profit per period for a project or product. Every input must come from a verifiable public source, a named comparator, or an explicit user constraint. Never guess round numbers.

## Contents
- [1. Anti-Guessing Rules](#1-anti-guessing-rules)
- [2. Where to Source Real Benchmarks by Business Model](#2-where-to-source-real-benchmarks-by-business-model)
- [3. Mandatory Assumption and Benchmark Ledger](#3-mandatory-assumption-and-benchmark-ledger)
- [4. Core Accounting Equations](#4-core-accounting-equations)
- [5. Running the Calculator Script](#5-running-the-calculator-script)

## 1. Anti-Guessing Rules

1. **Prohibited shortcuts**: Never invent placeholder assumptions such as "assume 5% conversion," "assume 20% month-over-month growth," "assume 85% SaaS gross margin" (especially on AI/API products), or "assume 0% churn."
2. **Required source tag on every parameter**:
   - `S#`: Direct Tier 1 or Tier 2 public source retrieved in the current research session (for example live Stripe/Paddle fee page, live cloud/LLM pricing page, ChartMogul retention benchmark for the matching ACV tier, verified Acquire.com comparator).
   - `ADJACENT:S#`: Verified benchmark from the closest comparable product category or channel when exact niche data does not exist. Always state the adjustment rationale in the ledger's caveat column.
   - `USER`: Explicit constraint supplied by the user (for example weekly founder hours, opportunity hourly rate, upfront cash budget, target starting price).
   - `UNVERIFIED`: No credible benchmark exists. Do not invent a smooth growth curve on top of an `UNVERIFIED` traffic or conversion input; instead, keep it visible in the audit table and lead with **reverse break-even math** (the exact minimum paid customers, conversion rate, or traffic needed to break even).
3. **Never confuse top-line revenue with profit**: Always deduct refunds, payment/platform cuts, variable COGS (including free-tier subsidy), acquisition spend, and fixed overhead before stating profit.
4. **Always show cash profit and economic profit separately**: A side project netting $400/month cash looks positive on a P&L until you divide by 50 monthly hours ($8/hr) plus 200 upfront build hours. Showing both prevents hidden time traps.

## 2. Where to Source Real Benchmarks by Business Model

Pull current numbers from live pages and recent reports during each research run instead of relying on memory.

### B2B, Micro-SaaS, and Indie Web Apps
- **Conversion and funnel rates**: ChartMogul SaaS Benchmarks / Conversion Reports (distinguish freemium vs. no-card free trial vs. card-required trial), OpenView PLG Benchmarks, First Page Sage / industry landing-page conversion datasets.
- **Churn and retention by ACV**: ChartMogul SaaS Retention Report (segment by ARPA bracket: <$25/mo, $25-$100/mo, $100-$500/mo, >$1,000/mo; distinguish monthly vs. annual plans), Paddle/ProfitWell benchmarks, Stripe involuntary churn / payment failure studies.
- **Real indie/micro-SaaS revenue comps**: Baremetrics Open Startups (`baremetrics.com/open`), Acquire.com Multiples Reports and verified listing medians, TrustMRR / public founder revenue disclosures, public company S-1/10-K filings for upper-bound comps.

### Mobile and Consumer Subscription Apps
- **Trial conversion, paywall conversion, renewal, and LTV**: RevenueCat State of Subscription Apps (segmented by iOS vs. Android, category, and price tier), Appfigures market intelligence.
- **Store take rates**: Live Apple App Store Small Business Program (15% under $1M net proceeds, 30% standard) and Google Play service fee schedule (15% on first $1M/year and subscriptions, 30% standard).

### Open-Source Software, CLI Tools, and Developer Products
- **Monetization comps**: Open Collective public ledgers, GitHub Sponsors public sponsor counts/tiers, published open-core conversion disclosures (typically low single-digit % of active self-hosted users converting to paid cloud or enterprise tiers; always cite the specific published benchmark or disclosure you pull).
- **Demand vs. monetization reality**: GitHub stars, package downloads (npm, PyPI, crates.io, Docker Hub), and release counts measure adoption interest, not willingness to pay. Never apply SaaS visitor-to-paid rates directly to raw package download numbers.

### One-Time Desktop Apps, Indie Games, Plugins, and Digital Products
- **Platform take rates and refunds**: Steamworks distribution cut (30% up to $10M) and refund benchmarks, itch.io revenue share, Gumroad / Lemon Squeezy / Paddle merchant-of-record live fee schedules, JetBrains / Shopify / Chrome / Atlassian Marketplace revenue-share pages.
- **Volume comps**: SteamDB + Gamalytic / VG Insights / Boxleiter review-to-sales estimators (for Steam games, using comparable genre, review count, and price peers), marketplace install counts and review counts on direct competitors.

### Acquisition Costs (CAC) and Organic Ramp
- **Paid channels**: Live CPC/CPM benchmark studies (WordStream / LocaliQ Google Ads benchmarks, LinkedIn Ads, Reddit Ads, Meta Ads) paired with sourced landing-page conversion rates (`CAC = CPC / (visitor_to_signup * signup_to_paid)`).
- **Organic cold-start ramp**: New domains and zero-audience launches usually see near-zero search traffic in Months 1 to 3 and spiky, decaying launch traffic from Hacker News, Reddit, or Product Hunt. Never model smooth compounding exponential organic traffic in Month 1 without an existing owned audience.

### Live Variable COGS and Fixed Overhead
Always fetch current published pricing pages for the actual stack:
- **Payment / Merchant of Record**: Stripe standard card processing, Paddle, Lemon Squeezy, FastSpring, App Store / Play Store / Steam.
- **LLM and third-party APIs**: Live per-1M-token input/output pricing (OpenAI, Anthropic, Google, DeepSeek, etc.) multiplied by a realistic per-user monthly request budget (AI-heavy SaaS commonly runs 40% to 65% gross margin, compared to 80% to 90% for traditional software). Include free-tier API burn explicitly (`free_users * free_user_cogs`).
- **Infrastructure**: Live pricing from Hetzner, Fly.io, Cloudflare, Vercel, Render, Supabase, AWS/GCP, transactional email (Postmark/Resend/SES), object storage, and bandwidth egress.
- **Fixed legal and operational floor**: Domain renewal, Apple Developer ($99/yr) / Google Play ($25) / Steam Direct ($100/game) fees, code-signing certificates, accounting/VAT/tax software, business entity fees, and monitoring/error tracking.

## 3. Mandatory Assumption and Benchmark Ledger

Include this table directly above the profit-per-period P&L so every number is auditable at a glance:

```markdown
| Parameter | Bear | Base | Bull | Tier | Source & Date | Applicability Caveat |
| --- | --- | --- | --- | --- | --- | --- |
| Monthly price (ARPU) | $19 | $29 | $39 | T1 | [S2] (2026) | Anchored to 3 direct competitor entry/pro tiers |
| Payment / MoR fee | 5% + $0.50 | 5% + $0.50 | 5% + $0.50 | T1 | [S3] (2026) | Paddle published rate incl. global VAT handling |
| Variable COGS / paid user | $3.50 | $3.50 | $4.00 | T1 | [S4] (2026) | 500 LLM calls/mo at published API rates + DB share |
| Trial-to-paid (no card) | 4.0% | 6.0% | 10.0% | T2 | [S6] (2025) | ChartMogul self-serve B2B benchmark |
| Monthly logo churn | 7.0% | 5.0% | 3.0% | T2 | [S7] (2025) | ChartMogul <$25-$50 ARPA monthly plans |
| Fixed overhead / month | $45 | $65 | $120 | T1 | [S4] (2026) | VPS + managed Postgres + email + monitoring |
| Founder hours / month | 40 | 45 | 55 | USER | User scope | Support, marketing, bug fixes |
```

## 4. Core Accounting Equations

### Subscription / Recurring Models
- `retained[t] = active_paid[t-1] * (1 - churn_rate[t])`
- `active_paid[t] = retained[t] + new_paid[t]`
- `net_revenue[t] = active_paid[t] * price[t] * (1 - refund_rate[t])`
- `fees[t] = net_revenue[t] * platform_fee_pct[t] + active_paid[t] * payment_fixed_fee[t]`
- `cogs[t] = active_paid[t] * variable_cogs_per_user[t] + free_users[t] * variable_cogs_per_free_user[t]`
- `gross_profit[t] = net_revenue[t] - fees[t] - cogs[t]`
- `net_cash_profit[t] = gross_profit[t] - acquisition_spend[t] - fixed_costs[t]`
- `cumulative_cash[t] = cumulative_cash[t-1] + net_cash_profit[t]` (with `cumulative_cash[0] = -upfront_build_cost`)
- `economic_profit[t] = net_cash_profit[t] - (founder_hours[t] * founder_hourly_rate)`
- `effective_hourly_rate[t] = net_cash_profit[t] / founder_hours[t]`

### Reverse Break-Even and Unit Economics (Always Compute)
Even when top-of-funnel volume is uncertain, these metrics are exact once pricing, fees, COGS, churn, and fixed costs are sourced:

- `contribution_margin = price * (1 - refund_rate) * (1 - platform_fee_pct) - payment_fixed_fee - variable_cogs_per_user`
- `cash_breakeven_users = (fixed_costs + free_tier_subsidy + fixed_marketing_spend) / contribution_margin`
- `economic_breakeven_users = (fixed_costs + free_tier_subsidy + fixed_marketing_spend + founder_hours * founder_hourly_rate) / contribution_margin`
- `gross_margin_ltv = contribution_margin / churn_rate`
- `cac_payback_periods = effective_cac / contribution_margin`
- `steady_state_user_cap = new_paid_per_period / churn_rate` (shows the exact customer ceiling imposed by churn if acquisition plateaus)
- `required_monthly_traffic_for_target = needed_new_paid / (signup_rate * paid_conversion_rate)`

### One-Time Purchase / License / Game Models
- `net_units[t] = gross_units[t] * (1 - refund_rate[t])`
- `net_revenue[t] = net_units[t] * unit_price[t]`
- `contribution_margin_per_net_unit = unit_price * (1 - platform_fee_pct) - payment_fixed_fee - variable_cogs_per_unit - (paid_cac / (1 - refund_rate))`
- Model launch decay explicitly via a per-period array (for example launch spike in Month 1 followed by a lower long tail and seasonal sale bumps), grounded in comparable titles or releases.

## 5. Running the Calculator Script

Always run [../scripts/profit_model.py](../scripts/profit_model.py) instead of calculating cohort math by hand (command paths below are relative to the skill directory root).

### Inspect starter schemas
```bash
python3 scripts/profit_model.py --sample subscription
python3 scripts/profit_model.py --sample onetime
```

### Run a model and enforce source auditing
```bash
python3 scripts/profit_model.py --strict model.json
# Or pipe JSON directly via stdin:
python3 scripts/profit_model.py --strict --stdin <<'EOF'
{ ... }
EOF
```

### Supported flags
- `--format markdown|json`: Markdown tables for direct inclusion in reports (default) or structured JSON.
- `--strict`: Exits with code `2` if any numeric parameter omits a `source` tag (`MISSING_SOURCE`). Parameters tagged `ADJACENT:S#`, `UNVERIFIED`, or `USER` pass `--strict` while remaining listed in the Source Attribution Audit table for transparency.

### Interpreting automatic script warnings
Treat every warning printed by `profit_model.py` as a finding to address in the report's Risks and Verdict sections:
- **Contribution margin <= 0**: Fatal pricing or COGS flaw; adding customers increases losses.
- **LTV:CAC < 3.0x** or **CAC payback > 12 periods**: Paid acquisition is unsustainable for a bootstrapped project.
- **No cumulative cash break-even within modeled horizon**: Upfront costs exceed 12-month cash recovery.
- **Effective founder rate below opportunity cost**: Cash profit exists on paper, but the return on time fails to justify building unless the project is non-commercial or has a credible path to scale past Month 12.
