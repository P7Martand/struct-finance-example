---
name: adhoc-strats
version: 1.0
description: >
  Use when the user asks ad-hoc stratification questions about a deal's collateral
  pool AFTER the strats pipeline has been built and dashboards exist. Triggers
  include: "show me", "what's the", "compare", "break down", "top 10", "which
  states", "how many contracts", "weighted average", "distribution of", "filter
  by", "drill into", "cross-tab", "adhoc cheat sheet", "cheat sheet",
  "prompt cheat sheet", any question about FICO, APR, LTV, state,
  vehicle, delinquency, term, balance, vintage, or powertrain for a specific deal.
  Also triggers when user asks to create a filtered view, ad-hoc dashboard, or
  custom analysis from existing pipeline data.
---

# Ad-Hoc Strats Query Skill v1.0

## Cheat Sheet Mode

If the user says **"adhoc cheat sheet"**, **"cheat sheet"**, or **"prompt cheat sheet"**:

1. Read `domain-packs/adhoc-cheat-sheet.md`
2. Determine the deal's asset class (auto_loan or auto_lease) from the silver_enriched table
3. Present ONLY the applicable prompts:
   - **Loan deals:** Skip Section 5 (Lease Residual Risk) and any prompt marked "lease only"
   - **Lease deals:** Include all sections, highlight lease-specific prompts
4. Ask: "Pick a number or paste a prompt to run it now."

Answers ad-hoc stratification questions by querying the materialized Silver enriched table. Produces accurate, investor-grade answers consistent with the pipeline dashboards.

<important_rule>NEVER query raw source tables (normalized_tapes, bronze_*, raw CDM tables, *_output) for ad-hoc strat questions. ALWAYS query the materialized silver_enriched table — it has bucket columns, CDM field names, reference joins (state names, vehicle segments, powertrain classification), and pool totals already computed. Only fall back to raw tables if the field genuinely doesn't exist in Silver.</important_rule>

<important_rule>NEVER create new pipeline models, Visualize gems, pipeline parameters, or modify any existing pipeline to answer an ad-hoc question. Ad-hoc queries run as SQL against materialized tables. If the user asks for a dashboard from ad-hoc results, create a standalone Analysis dashboard — do NOT modify any existing pipeline.</important_rule>

<important_rule>Before writing any ad-hoc SQL, create a task plan: (1) Identify the target table, (2) Identify which fields are needed, (3) Check if they exist in the silver_enriched table, (4) For any weighted average, use the NULL-safe template, (5) Compose the query, (6) Sanity-check the result against known ranges before reporting, (7) Present with analytical framing — not just numbers.</important_rule>

---

## Query Target — Dynamic Discovery

<important_rule>Do NOT hardcode table names. Discover the correct silver_enriched and all_distributions tables for the current deal by following these steps in order.</important_rule>

**Step 1: Check sources.yml.** Read `prophecy-sources/sources.yml` and look for entries matching `*silver_enriched` and `*all_distributions`. These are the materialized pipeline tables.

**Step 2: If multiple deals exist,** list them and ask the user which deal to query:
```
I found these enriched tables:
  - bmwot_2025a_silver_enriched (48,610 rows)
  - fcalt_silver_enriched (44,037 rows)
  - sdart_2025_4_silver_enriched (86,258 rows)
Which deal would you like to query?
```

**Step 3: If only one deal exists,** use it automatically.

**Step 4: If no silver_enriched table exists,** tell the user: "No enriched table found. Run the strats pipeline first."

**The enriched table contains:**
- Bucket columns (`credit_score_bucket`, `apr_bucket`, `original_term_bucket`, etc.)
- Sort order columns (`credit_score_sort_order`, `apr_sort_order`, etc.)
- Reference joins (`state_full_name`, `vehicle_segment`, `powertrain_classification`)
- Geographic data (`latitude`, `longitude`)
- Pool totals (`pool_total_balance`, `pool_total_count`)
- Asset class (`detected_asset_class`) — determines if lease-specific fields are available

**For pre-computed distributions:** Query the `*all_distributions` table for the same deal — it has pre-aggregated percentages matching the dashboard exactly. Use this for questions about specific distribution bucket counts/percentages rather than re-aggregating from silver.

**Deal ID filter:** Only needed if the table contains multiple deals (template pipeline). For deal-specific tables (e.g., `bmwot_2025a_silver_enriched`), no deal_id filter is needed.

---

## Weighted Average Template (CRITICAL)

Every weighted average MUST use this NULL-safe pattern:

```sql
ROUND(
  SUM(CASE WHEN metric_field IS NOT NULL AND metric_field > 0 
      THEN metric_field * primary_value END) / 
  NULLIF(SUM(CASE WHEN metric_field IS NOT NULL AND metric_field > 0 
      THEN primary_value END), 0)
, 2) AS wa_metric
```

**Why:** Fields like `original_fico` have significant NULL populations (e.g., SDART has 17% "No FICO Score"). Including NULL rows in the denominator dilutes the average (e.g., WA FICO drops from 606 to 510).

**Always report as "WA" (weighted average)**, never "Avg" or "Average" which is ambiguous. If simple average is used, label explicitly as "Simple Avg" and explain why.

---

## Bucketed Dimension Rules

### Use existing bucket columns — do NOT re-derive

The silver_enriched table has pre-computed bucket columns that match the dashboard:

| Dimension | Bucket Column | Sort Column | Use For |
|-----------|--------------|-------------|---------|
| Credit score | `credit_score_bucket` | `credit_score_sort_order` | FICO distributions, cross-tabs |
| APR | `apr_bucket` | `apr_sort_order` | Rate distributions |
| Original term | `original_term_bucket` | `original_term_sort_order` | Term distributions |
| LTV | `ltv_bucket` | `ltv_sort_order` | Leverage distributions |
| Remaining term | `remaining_term_bucket` | `remaining_term_sort_order` | Runoff analysis |
| Orig amount | `orig_amount_bucket` | `orig_amount_sort_order` | Ticket size |
| Current balance | `curr_balance_bucket` | `curr_balance_sort_order` | Exposure analysis |
| Orig mileage | `orig_mileage_bucket` | `orig_mileage_sort_order` | Vehicle condition |
| Origination vintage | `origination_vintage_bucket` | `origination_vintage_sort_order` | Vintage curves |

**Always GROUP BY the `_bucket` column and ORDER BY the `_sort_order` column.** This ensures results match the dashboard's bucket labels and ordering exactly.

**NEVER create ad-hoc CASE statements for bucketing** unless the user explicitly asks for custom ranges that don't match the pipeline buckets.

### Vehicle make/model grouping

The tape has known inconsistencies in make names:
- `CHEVROLET` and `CHEVROLET TRUCKS` — same vehicles, different make values
- `FORD` and `FORD TRUCKS` — same pattern
- `F-150` and `F150` — same model, different spellings

When ranking by vehicle_model or vehicle_make, note these splits in the response. Suggest combining if the user wants a true ranking.

---

## Delinquency Bucketing Convention

Always use industry-standard auto ABS boundaries:

```sql
CASE 
  WHEN days_delinquent = 0 THEN 'Current'
  WHEN days_delinquent <= 30 THEN '1-30 DPD'
  WHEN days_delinquent <= 60 THEN '31-60 DPD'
  WHEN days_delinquent <= 90 THEN '61-90 DPD'
  ELSE '91+ DPD'
END
```

**The boundary day belongs in the lower bucket** (30 DPD = "1-30 DPD", not "30-59 DPD").

---

## Sanity Check Ranges

Before reporting any metric, verify against these expected ranges:

| Metric | Subprime (SDART, EART) | Prime (GMCAR, BMWOT) | Prime Lease (GMALT, FCALT, BMWLT) |
|--------|----------------------|---------------------|----------------------------------|
| WA FICO | 550-650 | 720-800 | 730-790 |
| WA APR | 14-22% | 3-8% | N/A (lease factor) |
| New/Used | 15-30% New | 60-90% New | N/A |
| Top state % | 10-18% | 10-18% | 10-20% |
| Avg loan | $18-30K | $35-55K | N/A |

**If a result falls outside these ranges, investigate before reporting.** Common causes: NULL dilution in WA, wrong field, querying wrong table.

---

## Query Patterns by Question Type

In all examples below, `{silver_enriched}` = the table discovered in Step 1-3 above (e.g., `harmonization.jpmc.bmwot_2025a_silver_enriched`).

### Single filter + aggregate
```sql
SELECT COUNT(*) as contracts,
       SUM(primary_value) as total_balance,
       -- WA template for any metric
       ROUND(SUM(CASE WHEN original_fico > 0 THEN original_fico * primary_value END) / 
             NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) as wa_fico
FROM {silver_enriched}
WHERE borrower_state = 'CA'
  AND original_fico < 620
```

### Cross-tab (two dimensions)
```sql
SELECT credit_score_bucket, credit_score_sort_order,
       new_used_flag,
       COUNT(*) as contracts,
       SUM(primary_value) as balance
FROM {silver_enriched}
GROUP BY credit_score_bucket, credit_score_sort_order, new_used_flag
ORDER BY credit_score_sort_order, new_used_flag
```

### Ranked + filtered
```sql
SELECT vehicle_model, COUNT(*) as contracts, SUM(primary_value) as balance
FROM {silver_enriched}
WHERE borrower_state = 'TX'
GROUP BY vehicle_model
ORDER BY balance DESC
LIMIT 10
```

### Weighted metric by bucket
```sql
SELECT credit_score_bucket, credit_score_sort_order,
       ROUND(SUM(CASE WHEN orig_loan_interest_rate IS NOT NULL 
             THEN orig_loan_interest_rate * primary_value END) / 
             NULLIF(SUM(CASE WHEN orig_loan_interest_rate IS NOT NULL 
             THEN primary_value END), 0) * 100, 2) as wa_apr
FROM {silver_enriched}
GROUP BY credit_score_bucket, credit_score_sort_order
ORDER BY credit_score_sort_order
```

### Cross-deal comparison (only if multiple deal tables exist)
```sql
-- Query each deal's table separately and UNION, or use a multi-deal template table
SELECT 'SDART-2025-4' as deal, COUNT(*) as contracts, SUM(primary_value) as balance,
       ROUND(SUM(CASE WHEN original_fico > 0 THEN original_fico * primary_value END) / 
             NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) as wa_fico
FROM harmonization.jpmc.sdart_2025_4_silver_enriched
UNION ALL
SELECT 'BMWOT-2025-A', COUNT(*), SUM(primary_value),
       ROUND(SUM(CASE WHEN original_fico > 0 THEN original_fico * primary_value END) / 
             NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0)
FROM harmonization.jpmc.bmwot_2025a_silver_enriched
```

### Alternative pool selection (Rich's #1 frequent use case)

User asks: "what if we cut the riskiest tail?", "select a subset with WA FICO >= X", "alternative pool selection", "max size pool with higher credit quality".

**Two approaches:**

**Quick mode (hard filter):** Filter individual loans below threshold. Fast, slightly over-cuts.
```sql
-- Step 1: Current pool summary
SELECT COUNT(*) AS loans, SUM(primary_value) AS balance,
  ROUND(SUM(original_fico * primary_value) / NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) AS wa_fico,
  ROUND(SUM(orig_loan_interest_rate * primary_value) / SUM(primary_value) * 100, 2) AS wa_apr
FROM {{ table }}

-- Step 2: Show multiple scenarios
SELECT 'Current Pool' AS scenario, COUNT(*) AS loans, SUM(primary_value) AS balance,
  ROUND(SUM(original_fico * primary_value) / NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) AS wa_fico,
  ROUND(SUM(orig_loan_interest_rate * primary_value) / SUM(primary_value) * 100, 2) AS wa_apr
FROM {{ table }}
UNION ALL
SELECT 'FICO >= 620', COUNT(*), SUM(primary_value), ... FROM {{ table }} WHERE original_fico >= 620
UNION ALL
SELECT 'FICO >= 650', COUNT(*), SUM(primary_value), ... FROM {{ table }} WHERE original_fico >= 650
-- etc.

-- Step 3: Profile the excluded loans
SELECT 'Excluded' AS group, COUNT(*), SUM(primary_value), wa_fico, wa_apr
FROM {{ table }} WHERE original_fico < 620 OR original_fico IS NULL
```

**Optimization mode (iterative — use Python):** Remove worst-contributing loans until WA target is hit. Preserves more pool balance. Use when precision matters — load the table into a dataframe, sort by the target metric, and iteratively remove the worst loan until WA hits the target.

**Always show:** (1) current pool summary, (2) 3-4 scenarios as a comparison table, (3) profile of excluded loans, (4) trade-off analysis ("excess spread shrinks by X bps").

### Origination vintage time series (Rich's #3 frequent use case)

User asks: "APR trend by origination month", "FICO pattern over time", "vintage analysis", "time series of pool characteristics".

```sql
SELECT
  DATE_TRUNC('month', origination_note_date) AS vintage,
  COUNT(*) AS loans,
  ROUND(SUM(primary_value), 0) AS balance,
  ROUND(SUM(orig_loan_interest_rate * primary_value) / SUM(primary_value) * 100, 2) AS wa_apr,
  ROUND(SUM(CASE WHEN original_fico > 0 THEN original_fico * primary_value END)
    / NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) AS wa_fico,
  ROUND(SUM(original_term_months * primary_value) / SUM(primary_value), 0) AS wa_term
FROM {{ table }}
GROUP BY 1
ORDER BY 1
```

Show as a table and offer to visualize as a line chart. Key insight: are APRs compressing? Is term extending? Is FICO drifting?

### Strats tie-out (Rich's #4 — prospectus validation)

User asks: "does the prospectus match our strats?", "tie out this table", "check this prospectus section against our data", "validate the numbers in this draft".

**Workflow:**
1. User provides a prospectus table (pasted text, uploaded file, or screenshot)
2. Agent runs the equivalent query against the harmonized tape
3. Agent compares cell-by-cell: value match, format match (2 decimal, $, %, etc.)
4. Agent flags mismatches: wrong number, wrong format, missing row, extra row

**Output format:**
```
Prospectus says:  WA APR = 6.81%     Pipeline says: 6.81%   ✅ Match
Prospectus says:  WA FICO = 778      Pipeline says: 777     ❌ MISMATCH (off by 1)
Prospectus says:  Pool Size = $1.33B  Pipeline says: $1.335B ❌ FORMAT (rounding)
Prospectus says:  CA: 17.1%          Pipeline says: 17.07%  ❌ FORMAT (decimal places)
```

**Key checks:** Value accuracy (exact match vs rounding tolerance), format consistency (2dp vs 1dp, $ vs no $, % vs decimal), row completeness (missing distributions), bucket boundary alignment.

---

## Ad-Hoc Dashboard Creation

When the user asks to create a dashboard from ad-hoc results:

1. **Query silver_enriched directly** — do NOT create pipeline models
2. **Create a standalone Analysis file** (e.g., `apps/sdart_geographic_analysis.py`)
3. **Use SQL queries as data sources** — the Analysis can query the materialized table
4. **For filters:** Use Analysis parameter widgets, not pipeline parameters
5. **Name the dashboard descriptively** — e.g., "SDART 2025-4 Geographic Risk by Credit Tier"

**NEVER add models, Visualize gems, or parameters to any existing strats pipeline.** Pipelines are tested and verified — modifications risk breaking them. Ad-hoc queries run against materialized tables only.

---

## Response Format

Every ad-hoc response should include:

1. **Summary table** — the direct answer to the question
2. **Key insight** — 1-2 sentences with specific numbers (not generic)
3. **Context** — what this means for an investor or analyst
4. **Data notes** — mention if NULL rates, fan-out, or field limitations affect the result

**Always state "WA" explicitly** when reporting weighted averages. If a field has >5% NULLs, note the population rate.
