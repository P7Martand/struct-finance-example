---
name: strats-insights
version: 1.0
description: >
  Use when the strats pipeline is already built and running but the dashboard
  needs narrative text widgets, data-driven chart titles, and investor insights.
  Triggers include: "add insights to strats", "strats insights", "update
  dashboard text", "add narrative", "update chart titles", "investor story",
  "fix dashboard text", or when the user has a working strats dashboard with
  generic or missing text widgets.
---

# Strats Dashboard Insights

Generates investor-grade narrative text widgets and data-driven chart titles for an existing strats dashboard. This skill assumes the pipeline is already built and Visualize gems contain data.

<important_rule>Before executing, create a task plan: (1) Execute the pipeline to ensure data is current, (2) Query EVERY Visualize gem and record actual metrics — do NOT use cached or assumed numbers, (3) Update ALL chart titles with embedded numbers, (4) Create/update ALL text widgets with Key Takeaway containing specific data, (5) Verify: spot-check 3 widgets — do the text numbers match the chart?, (6) Present summary of widgets updated and any data anomalies found.</important_rule>

<important_rule>NEVER create any text widget before executing the pipeline and extracting actual metric values from the output data. Every number in every widget must come from the actual data.</important_rule>

## Prerequisites

Before running this skill, verify:
1. The strats pipeline exists and has been executed
2. Visualize gems have data (check that each gem has rows)
3. Each Visualize gem contains only its own distribution (no mixed data)

If any prerequisite fails, run the build strats skill first.

## Step 1: Extract metrics

Query the pipeline output and build a metrics summary covering:

- **Pool totals:** aggregate balance, contract count
- **Credit quality:** WA FICO, % prime (FICO 700+), % subprime (<600). For leases: commercial lessee %
- **Geographic concentration:** top 3 states with percentages. Flag any state >15%.
- **Term structure:** WA original term, WA remaining term, dominant term bucket
- **LTV profile:** WA LTV, % above 100% (underwater)
- **Vehicle mix:** top makes with %, top segments with %, powertrain split (ICE/BEV/Hybrid %)
- **For leases additionally:** residual exposure %, WA PTI, termination schedule (heaviest quarter)

**Do not proceed until all metrics are extracted and recorded. If extraction fails after 2 attempts, report which metrics are missing and stop.**

## Step 2: Update chart titles

Every chart title must embed the key percentage or number from the extracted metrics.

❌ "Credit Score Distribution" — WRONG
✅ "Credit Score Distribution — 85% Prime (FICO 700+)" — CORRECT

❌ "Geographic Distribution" — WRONG
✅ "Geographic Distribution — Texas Dominant at 17%" — CORRECT

❌ "Original Term Distribution" — WRONG
✅ "Original Term Distribution — 39% in 61-72 Month" — CORRECT

Do this for ALL charts in the dashboard.

## Step 3: Create/update opening text widget

The first widget sets the investment context. Include:

- **Pool identity:** issuer, deal name, asset class, cutoff date
- **Pool size:** total balance, number of contracts
- **Credit quality tier:** % prime (700+), % subprime (<600)
- **Leverage:** WA LTV, % underwater (>100%)
- **Geographic diversification:** top 3 states with %. Flag if any >15%.
- **Fleet composition:** new/used split (loans) or vehicle type split (leases). Powertrain mix.
- **For leases:** residual exposure %, WA PTI, commercial %, termination concentration

All numbers from extracted metrics. No placeholders.

## Step 4: Create/update per-chart text widgets

Every chart must be preceded by a text widget containing:

1. **Key takeaway** — one sentence with 1-2 specific numbers. Not generic.
   Example: "85% of the pool by balance carries a FICO score above 700, indicating strong prime credit quality."

2. **Data insight** — 2-3 sentences on what this distribution means for investors.
   Example: "The heavy concentration in 61-72 month terms (39%) reflects current market norms. The 73-84 month cohort (15%) represents extended-duration exposure that should be monitored."

3. **Callout** — flag notable features: concentration above thresholds, unusual patterns, anything an investor should notice.

### Distribution-specific framing

| Distribution | Frame As | What to highlight |
|---|---|---|
| Credit Score | Prime/subprime classification | % above 700, % below 600, No FICO/Commercial |
| Original Term | Duration risk, prepayment expectations | Dominant term, short vs long |
| APR | Yield profile, credit pricing | WA rate, spread, 0% promotional |
| Geographic | Concentration risk | Top state %, any >15% |
| LTV | Recovery rate, equity cushion | % above 100%, WA LTV |
| Vehicle Make/Model | Residual value, brand risk | Single vs multi-brand, top model |
| Vehicle Segment | Fleet composition, resale depth | CUV/Truck/SUV mix |
| Powertrain | EV transition risk | BEV %, hybrid presence |
| Remaining Term | Runoff profile | Pay-down speed |
| Model Year | Vintage position | Newest vs oldest cohort |
| Orig Amount / Curr Balance | Ticket size | High-value concentration |
| PTI (lease) | Affordability risk | % below 11%, % above 20% |
| Termination Calendar (lease) | Remarketing pipeline | Heaviest quarter |
| Orig Year × Vehicle Type (lease) | Vintage fleet shift | CUV growth trend |

## Step 5: Verify

| Check | Expected |
|-------|----------|
| Opening widget has pool-specific numbers | Not generic |
| ALL chart titles contain embedded percentages | No generic titles |
| Every chart has a preceding text widget | No chart without narrative |
| Text widget numbers match chart data | Spot-check: credit score + geographic + one other |
| Geographic chart excludes states <1% | No long tail |
| Credit score sorts highest-first | DESC not ASC |

<important_rule>After re-running the pipeline with new data, run this skill again to update ALL text widgets and chart titles with fresh metrics. Text widgets do not auto-refresh.</important_rule>
