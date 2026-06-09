---
name: silver-profile
version: 2.0
description: >
  Use at the end of every successful harmonization run, or when the user asks
  to profile Silver data. Triggers include: "profile the silver", "data
  distribution", "what does this pool look like", "show me the data", "null
  analysis", "outlier flags", or auto-triggered after harmonization completes.
---

# Silver Data Profile

Generates a standardized data profile of Silver CDM tables after harmonization.

<important_rule>Before executing, create a task plan: (1) Confirm which CDM table to profile — ASK if ambiguous, (2) Run pool summary queries (balance, count, WA metrics), (3) Run distribution queries for ALL 12 fields listed in the standard prompt, (4) Run NULL/zero analysis and flag fields >5%, (5) WRITE profile to Documents/data_profiles/{deal_id}_silver_profile.md using Write tool, (6) Call update_files to persist, (7) Present summary and suggest next steps (strats build or bucket extraction).</important_rule>

## Before you start

Read `domain-packs/knowledge-bases/abs-common.md` for CDM column names and the `primary_value` weighting convention.

## Standard prompt

Use this exact prompt to query the Silver CDM tables:

```
Generate a Silver CDM data profile for the deal we just harmonized.

Query the Silver CDM tables in the warehouse and produce a markdown report with:

1. POOL SUMMARY: Total asset count, total pool balance (sum of primary_value),
   WA FICO (exclude NULL/0), WA APR, WA original term, WA remaining term,
   WA LTV, new/used split (count and balance).

2. DISTRIBUTION TABLES for each field (distinct values or ranges, count, sum of
   primary_value, % of total balance, min/max/mean/median):
   a. original_fico — 50-point bands
   b. orig_loan_interest_rate — 1% bands
   c. original_term_months — exact values
   d. orig_ltv — 10% bands
   e. borrower_state — top 15 + Other
   f. vehicle_make — top 10 + Other
   g. vehicle_model — top 15 + Other
   h. vehicle_type — full distribution
   i. new_used_flag — full distribution
   j. vehicle_year — full distribution
   k. days_delinquent — bucketed: Current, 1-30, 31-60, 61-90, 91+
   l. remaining_amortization_term — 12-month bands

3. NULL/ZERO ANALYSIS: For each field, null count and zero count with percentages.
   Flag any field where null+zero > 5%.

4. OUTLIER FLAGS: Numeric fields beyond 3 standard deviations — count + examples.

5. ASSET CLASS SPECIFIC: If auto_lease, also profile securitization_value,
   residual_value_at_origination, lease_term_months, scheduled_termination_date.
```

## 6. Critical Field Integrity Checks

<important_rule>
Run these checks AFTER the standard profile. They catch common harmonization errors that would silently break strats pipelines.
</important_rule>

**Date fields:**
- `origination_note_date`: must be non-NULL. If 100% NULL, the date format parser likely failed (common: source is 'MM/yyyy' but parser expected 'MM-dd-yyyy'). Check if `first_payment_date` or `modification_date` contains the real origination dates as a workaround.
- `first_payment_date`: must be non-NULL and after origination_note_date.

**String fields:**
- `vehicle_make`: check for trailing spaces (`LENGTH(vehicle_make) != LENGTH(TRIM(vehicle_make))`). Trailing spaces break GROUP BY in strats.
- `borrower_state`: must be exactly 2 characters, uppercase.

**Numeric format:**
- `orig_loan_interest_rate`: must be decimal (max < 1.0 means 0.05 = 5%). If max > 1.0, rates are stored as percentages and need dividing by 100.
- `orig_ltv`: must be ratio (1.05 = 105%). If max > 10, it's stored as percentage.

**Negative value checks:**
- `vehicle_age_months`: flag negative values (ABS-EE next-model-year vehicles). Should have been fixed with GREATEST(0,...) during harmonization.
- `loan_age`, `remaining_amortization_term`: should never be negative.

**Convention checks:**
- `original_term_months`: if max exceeds prospectus max (e.g., tape shows 74 but prospectus says max 72 payments), this is the ABS-EE calendar month convention. Note: "ABS-EE counts calendar months including both origination and maturity months. Subtract ~2 to get scheduled payment count."

**Semantic checks:**
- `modification_date`: if populated for 100% of loans, it's likely wrong (mapped from origination_date). Should be NULL for non-modified loans.
- `seller_subvented_flag`: if NULL rate > 10%, the subvented source field parsing may have failed (common: source value '0' not handled in CASE WHEN).

## 7. Strats Readiness Checklist

Answer YES/NO for each. If any is NO, note the workaround or flag as blocking.

| # | Check | Required for | Query |
|---|---|---|---|
| 1 | `primary_value` 100% non-NULL, all positive? | All strats | `SELECT COUNT(*) WHERE primary_value IS NULL OR primary_value <= 0` |
| 2 | `orig_loan_interest_rate` 100% non-NULL? | OM/RA APR, Replines, YSOC | Same pattern |
| 3 | `original_fico` populated (NULL < 5%)? | OM/RA FICO distribution | `SELECT COUNT(*) WHERE original_fico IS NULL OR original_fico = 0` |
| 4 | `original_term_months` 100% non-NULL? | OM/RA term distribution | Same pattern |
| 5 | `remaining_amortization_term` 100% non-NULL? | YSOC, Replines, seasoning | Same pattern |
| 6 | `scheduled_payment_amount` 100% non-NULL, positive? | YSOC (critical!) | Same pattern |
| 7 | `borrower_state` 100% non-NULL, valid codes? | OM/RA geographic | `SELECT COUNT(*) WHERE borrower_state IS NULL OR LENGTH(borrower_state) != 2` |
| 8 | `vehicle_make` non-NULL, no trailing spaces? | OM/RA vehicle make | See string checks above |
| 9 | `new_used_flag` non-NULL, values 'New'/'Used'? | OM/RA new/used | `SELECT DISTINCT new_used_flag` |
| 10 | `orig_ltv` populated or intentionally NA? | OM/RA LTV | Check NULL rate; NA is fine for BMWOT |
| 11 | `origination_note_date` populated or workaround? | Vintage time series | If NULL, can use first_payment_date |
| 12 | YSOC threshold known from prospectus? | Replines, YSOC | Manual check — look for "Required Rate" in prospectus |

## Output location

Save to: `Documents/data_profiles/{deal_id}_silver_profile.md`

One file per deal per harmonization run. Overwrite on re-harmonization.

## Why this matters

The Silver profile bridges harmonization → strats. It shows actual data distributions, catches format/convention issues, and confirms the tape is ready for OM/RA/Replines/YSOC pipeline builds.

## After generating

Suggest next steps based on readiness checklist:
- All YES: "Tape is ready. You can now build OM/RA/Replines/YSOC strats."
- Any NO with workaround: "Tape has [N] issues with workarounds. See profile for details."
- Any NO blocking: "Tape has blocking issues: [list]. Fix before building strats."
