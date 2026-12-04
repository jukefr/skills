# Market Research Report Templates

Select the template matching the requested depth tier. Keep prose plain, concrete, and decision-focused. Lead with the verdict and skip background narration.

## Contents
- [Template A: Tier 1 (Rapid Reality Check)](#template-a-tier-1-rapid-reality-check)
- [Template B: Tier 2 (Full Pre-Build Market and Profit Dossier)](#template-b-tier-2-full-pre-build-market-and-profit-dossier)
- [Template C: Tier 3 (Specialized Studies)](#template-c-tier-3-specialized-studies)
- [Pre-Delivery Verification Checklist](#pre-delivery-verification-checklist)

---

## Template A: Tier 1 (Rapid Reality Check)

Use for quick pre-idea sanity checks, weekend tools, or initial triage before committing to a full dossier.

```markdown
# Rapid Reality Check: <Project / Idea>

## Verdict
- **Decision**: Go / Dig Deeper / Pivot / Kill
- **Confidence**: High / Medium / Low
- **Summary**: <2-3 direct sentences stating the core finding and why it passes or fails kill criteria.>
- **Biggest risk**: <Single highest-probability failure mode grounded in evidence.>

## Scope and Kill Criteria
- **Target buyer (ICP)**: <Specific segment, geography, stack/context>
- **Monetization model**: <SaaS / one-time / open-core / free OSS / etc.>
- **Kill criteria**: <2-3 concrete conditions that trigger a kill or pivot>

## Existing Alternatives (Direct and Indirect)
| Alternative | Type (Direct / Indirect / DIY) | Pricing / Model | Reality & Main Gap | Source |
| --- | --- | --- | --- | --- |
| ... | ... | ... | ... | [S1] |

## Demand and Pain Signals
- **Observed pain / workarounds**: <Concrete evidence from Reddit, HN, GitHub, or 2-3 star reviews [S#]>
- **Painkiller vs. vitamin**: <Fact + inference on whether buyers already spend time/money here>
- **Platform / distribution risk**: <Can an upstream platform absorb this? Is a reachable channel obvious?>

## Reverse Break-Even Floor (Source-Grounded)
- **Anchored price**: <$X/period [S#]>
- **Net contribution margin / customer**: <$Y after live payment/platform fees [S#] and variable COGS [S#]>
- **Monthly fixed floor**: <$Z [S#]> (+ <H> founder hrs/mo at <$R>/hr)
- **Break-even paying users**: <N cash / M economic>
- **Feasibility check**: <What traffic/conversion at published benchmarks [S#] is required to reach N and M?>

## Next Step
<One specific, cheap action: either kill, run 5 Mom Test interviews, or escalate to a Tier 2 Dossier.>

## Sources
- [S1] (T1, YYYY-MM) <Title>: <URL>
```

---

## Template B: Tier 2 (Full Pre-Build Market and Profit Dossier)

Default template for evaluating a serious project, SaaS, app, game, or product launch before building.

```markdown
# Market Research Dossier: <Project / Product Name>

## 1. Verdict and Executive Summary
- **Decision**: Go / Conditional Go / Pivot / Kill
- **Confidence**: High / Medium / Low
- **Executive summary**: <3-4 concrete sentences connecting demand, competition, realistic 12-month profit per period, and kill criteria directly to the verdict.>
- **Core reasons**:
  1. <Evidence-backed driver [S#]>
  2. <Evidence-backed driver [S#]>
  3. <Evidence-backed driver [S#]>
- **Primary risk**: <Top risk that could invalidate the thesis>

## 2. Research Scope, Assumptions, and Kill Criteria
- **Decision**: <Exact build / price / wedge choice>
- **Target ICP**: <Strict definition>
- **Geography & horizon**: <Region, 12-month / 24-month horizon>
- **Execution constraints**: <Solo/team, upfront budget, weekly hours, opportunity rate>
- **Kill criteria**:
  1. <Measurable condition>
  2. <Measurable condition>
  3. <Measurable condition>

## 3. Demand, Pain, and Voice-of-Customer Evidence
- **Trigger events**: <What recent event forces buyers to act [S#]>
- **Current scrappy workarounds**: <What people pay for or duct-tape today [S#]>
- **Four Forces assessment**:
  - Push / Pull: <Concrete drivers>
  - Anxiety / Habit: <Switching friction and trust hurdles>
- **VoC evidence log**:

| Source / Channel | Recurring Complaint or Signal | Frequency / Strength | Citation |
| --- | --- | --- | --- |
| G2/Capterra (2-3 star) | ... | ... | [S#] |
| Reddit / HN | ... | ... | [S#] |
| GitHub Issues / Forums | ... | ... | [S#] |

## 4. Competitors and Positioning Wedge
### Direct and indirect alternatives
| Competitor | Type | Pricing & Value Metric | Strengths | Documented Weaknesses | Distribution | Platform / Moat Notes | Source |
| --- | --- | --- | --- | --- | --- | --- | --- |
| ... | Direct / Indirect / DIY | ... | ... | ... | ... | ... | [S#] |

### Proposed positioning wedge (April Dunford framework)
- **Competitive alternatives**: <What buyers use if this does not exist>
- **Unique capabilities**: <What this product can do that alternatives do not>
- **Value delivered**: <Concrete outcome>
- **Best-fit customer segment**: <Tightest high-pain wedge>
- **Market category**: <Category buyers already understand>

## 5. Bottom-Up Market Sizing and Go-to-Market Feasibility
### Bottom-up TAM / SAM / SOM
| Metric | Formula & Countable Anchor | Bear | Base | Bull | Sources |
| --- | --- | ---: | ---: | ---: | --- |
| TAM | `<Global ICP count> x <ACV>` | ... | ... | ... | [S#] |
| SAM | `<Reachable ICP count> x <ACV>` | ... | ... | ... | [S#] |
| SOM (Yr 1-3) | `<Operational capture from GTM & P&L>` | ... | ... | ... | [S#] |

- **Top-down sanity check & reconciliation**: <Compare against credible Tier 1/2 macro totals; explain any >3x gap.>

### Go-to-market channels
| Channel | Reachable Audience Signal | Ramp Lag | Sourced Cost / Cut | Saturation & Risks | Source |
| --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | ... | [S#] |

## 6. Realistic Profit per Period (Source-Grounded)
### Assumption and benchmark ledger
| Parameter | Bear | Base | Bull | Tier | Source & Date | Applicability Caveat |
| --- | --- | --- | --- | --- | --- | --- |
| ... | ... | ... | ... | T1/T2/USER | [S#] (YYYY) | ... |

### Scenario summary, unit economics, and period-by-period P&L
<Paste exact verified Markdown output from `scripts/profit_model.py --strict` here, including Scenario Summary, Bear/Base/Bull period P&L tables, script warnings, and the Source Attribution Audit.>

### Financial takeaways
- **Cash vs. time reality**: <Plain interpretation of cumulative cash, break-even period, steady-state churn cap, and effective founder $/hr.>
- **Sensitivity drivers**: <Which 2 variables swing the outcome most (for example churn, ARPU, or API COGS)?>

## 7. Contrarian Evidence, Risks, and Pre-Mortem
- **Disconfirming evidence & failed peers**: <Real examples of shut-downs, stalls, or platform absorption [S#]>
- **Analysis of Competing Hypotheses (if ambiguous)**: <Compact ACH table showing which explanation has fewest contradictions>
- **Pre-Mortem (6-12 months post-launch)**:
  1. <Most likely failure mode grounded in evidence -> mitigation or kill trigger>
  2. <Second failure mode -> mitigation or kill trigger>
  3. <Third failure mode -> mitigation or kill trigger>

## 8. Known Unknowns and Primary Validation Plan
- **What desk research cannot prove**: <Explicit list of unverified demand/WTP/retention risks>
- **Recommended validation sprint (cheapest falsifying test)**:
  - Experiment: <Mom Test interviews / Van Westendorp survey / smoke test / concierge pre-sale>
  - Sample target: <Exact audience and count>
  - Pass threshold: <Concrete numeric bar to greenlight build>
  - Fail threshold: <Concrete bar to pivot or kill>

## 9. Sources
| ID | Tier | Date | Source Title & Publisher | URL | Notes / Flags |
| --- | --- | --- | --- | --- | --- |
| [S1] | T1 | YYYY-MM | ... | https://... | (or `[STALE]`, `[AGENT-DIRECTED TEXT FLAGGED]`) |
```

---

## Template C: Tier 3 (Specialized Studies)

### C1. Technology or Vendor Evaluation
1. **Verdict & Recommended Option** (Winner, runner-up, deal-breakers)
2. **Evaluation Criteria & Constraints** (Workload, scale, budget, compliance, team skills)
3. **Architecture & Real Capability Matrix** (Verified from docs/benchmarks/issues, not brochures)
4. **Total Cost of Ownership per Period** (Run `scripts/profit_model.py` or a sourced cost table at 1x, 10x, and 100x usage using live pricing pages, noting egress/seat/overage traps)
5. **Operational, Security, and Lock-in Risks** (Uptime history, breaking changes, migration exit cost)
6. **Pilot / Proof-of-Concept Checklist** & **Sources**

### C2. Investor or Grant Diligence
1. **Fit Verdict** (Pursue / Low Priority / Skip, with rationale)
2. **Fund or Grant Profile** (Fund size, vintage, stage, check/award size, geography, decision timeline [S#])
3. **Thesis vs. Actual Portfolio Behavior** (Compare public blog claims against real recent investments/awards and potential portfolio conflicts [S#])
4. **Decision Makers & Warm Paths** (Relevant partner or program lead, past deals in adjacent domains [S#])
5. **Red Flags, Terms, and Mismatches** (Reporting burden, ownership/equity norms, licensing/IP constraints, historical founder feedback [S#])
6. **Outreach Angle & Sources**

---

## Pre-Delivery Verification Checklist

1. Confirm every `[S#]` URL appeared in retrieved results from this session and matches the claim attributed to it.
2. Confirm zero Tier 4 SEO market-report mill figures appear in TAM/SAM/SOM or the profit model.
3. Confirm `scripts/profit_model.py --strict` ran cleanly and every `UNVERIFIED` or `ADJACENT` input is surfaced honestly.
4. Check prose for clarity: remove filler openers, buzzwords, ungrounded superlatives, and repetitive summary closers.
