---
name: deal-metadata-injection
version: 1.0
description: >
  Use after the harmonization agent maps a tape to CDM v20. Injects deal-level
  metadata fields (deal_name, deal_id, asset_class, asset_type, cutoff_date,
  source_system, etc.) that don't exist in source tapes.
  Triggers include: "inject metadata", "fill deal fields", "set deal name",
  "post-harmonization metadata", "deal metadata", "which deal is this",
  "set the deal info", or when Silver CDM table has NULL deal_name/deal_id.
  Self-standing — all reference data is embedded below.
  Validated against 7 deals: SDART, GMCAR, BMWOT, EART (loans); FCALT, BMWLT, GMALT (leases).
---

# Deal Metadata Injection: Post-Harmonization Field Population

**Purpose:** After the harmonization agent maps a tape to CDM v20, several fields remain NULL because they don't exist in the source tape — they're deal-level metadata that must be injected from the prospectus, filing context, or derived logic. This document tells the agent exactly how to fill them.

**When to use:** After harmonization produces the Silver CDM table, run this as a post-processing step before the Gold strats pipeline.

<important_rule>Before executing, create a task plan: (1) Identify the deal from originatorName, filename, or user input — check the Deal Catalog first, (2) If the deal is NOT in the catalog, ASK the user for deal_name and deal_id — do NOT guess, (3) Set all Category A fields as literal values, (4) Verify Category B loan/lease field name mappings, (5) Run NULL scan on deal_name, deal_id, asset_class, as_of_date — report counts, (6) Present summary: fields set, fields verified, any NULLs remaining.</important_rule>

---

## Deal Catalog (7 verified deals)

| deal_id | deal_name | asset_class | asset_type | credit_tier | issuer_type | originator | servicer |
|---------|-----------|-------------|------------|-------------|-------------|------------|----------|
| SDART-2025-4 | Santander Drive Auto Receivables Trust 2025-4 | auto_loan | Loan | subprime | multi_brand | Santander Consumer USA Inc. | Santander Bank, N.A. |
| GMCAR-2026-1 | GM Financial Consumer Automobile Receivables Trust 2026-1 | auto_loan | Loan | prime | captive_oem | GM Financial | GM Financial |
| BMWOT-2025-A | BMW Vehicle Owner Trust 2025-A | auto_loan | Loan | prime | captive_oem | BMW Bank of North America | BMW Financial Services NA LLC |
| EART-2026-2 | Exeter Automobile Receivables Trust 2026-2 | auto_loan | Loan | deep_subprime | multi_brand | Exeter Finance LLC | Exeter Finance LLC |
| FCALT-2026-A | Ford Credit Auto Lease Trust 2026-A | auto_lease | Lease | prime | captive_oem | Ford Motor Credit Company LLC | Ford Motor Credit Company LLC |
| BMWLT-2025-2 | BMW Vehicle Lease Trust 2025-2 | auto_lease | Lease | prime | captive_oem | BMW Financial Services NA LLC | BMW Financial Services NA LLC |
| GMALT-2026-1 | GM Financial Automobile Leasing Trust 2026-1 | auto_lease | Lease | prime | captive_oem | GM Financial | GM Financial |

### How to identify a new deal

The agent should detect the deal from the tape's own fields:

| Tape Signal | How to Detect |
|-------------|--------------|
| `originatorName` / `assetTypeNumber` | First non-null value tells you the issuer. E.g., "SC" = Santander, "GM FINANCIAL" = GM, "Ford Credit" = Ford, "BMW Financial Services NA LLC" = BMW, "Exeter" = Exeter. |
| `assetNumber` prefix | Often contains a CIK or deal identifier. E.g., "0002099048" for GMCAR. |
| Filename convention | SEC filings often encode the deal: `gmcar261_pro.pdf`, `sdart254ex103.xml`, `eart2026-2_exhibit103.xml`. |
| The user will tell you | The user typically provides the deal name when starting harmonization. |

---

## Runtime Fields: Injection Rules

### Category A: Deal-level constants (set once for entire tape)

These fields have the SAME value for every row in the tape. Set them as literal values in the pipeline.

| CDM Field | Table | How to Populate | Example |
|-----------|-------|----------------|---------|
| `deal_name` | asset_core | From prospectus title or user input. Full legal trust name. | "GM Financial Consumer Automobile Receivables Trust 2026-1" |
| `deal_id` | asset_core | Short standardized ID: `SHELF-YEAR-SERIES`. Use the Deal Catalog above for known deals. For new deals, construct from shelf abbreviation + year + series. | "GMCAR-2026-1" |
| `asset_class` | asset_core | "auto_loan" if tape has `originalInterestRatePercentage` (loan schema). "auto_lease" if tape has `baseResidualValue` or `securitizationDiscountRate` (lease schema). | "auto_loan" |
| `asset_type` | asset_core | "Loan" if asset_class = auto_loan. "Lease" if asset_class = auto_lease. | "Loan" |
| `data_source_asset_subtype` | asset_core | Issuer-specific program label from the tape's `assetTypeNumber` field. Preserve raw value. | "SC", "BMW2025-A", "CIK number-Sequential asset number" |
| `cutoff_date` | asset_core | From the prospectus or bucket_config.md. This is the pool cutoff date, NOT the reporting period date. If unknown, use the earliest `reportingPeriodEndingDate` in the tape minus 1 month as an approximation. | "2025-11-30" |
| `tape_file_date` | asset_core | Date the tape was filed with the SEC. From the SEC filing metadata or filename. If unknown, leave NULL. | "2025-12-15" |
| `source_system` | counterparty_servicing | Label describing where the tape came from. | "SEC_EDGAR_ABS_EE", "INTERNAL_ORIGINATION", "BLOOMBERG" |
| `pipeline_run_id` | asset_core | Auto-generated by the pipeline. Use `CURRENT_TIMESTAMP()` cast to string, or a UUID. | "2026-04-10T22:15:00Z" |
| `bronze_loaded_at` | asset_core | Set to `CURRENT_TIMESTAMP()` when the Bronze pipeline processes the row. | "2026-04-10T22:15:00Z" |
| `silver_enriched_at` | asset_core | Set to `CURRENT_TIMESTAMP()` when the Silver pipeline enriches the row. | "2026-04-10T22:20:00Z" |

### Category B: Row-level fields derived from tape (should map but often don't)

These fields EXIST in the tape but the harmonization agent sometimes misses them due to naming differences between loan and lease schemas.

| CDM Field | Table | Loan Tape Source | Lease Tape Source | Notes |
|-----------|-------|-----------------|-------------------|-------|
| `as_of_date` | asset_core | `reportingPeriodEndingDate` | `reportingPeriodEndDate` | Different field names! The agent must handle both. |
| `reporting_period_begin_dt` | asset_core | `reportingPeriodBeginningDate` | `reportingPeriodBeginDate` | Different field names! |
| `originator_name` | counterparty_servicing | `originatorName` | `originatorName` | Same in both schemas. |
| `servicer_name` | counterparty_servicing | `primaryLoanServicerName` | `primaryLeaseServicerName` | Different field names! |
| `asset_added_indicator` | asset_core | `assetAddedIndicator` | `assetAddedIndicator` | Same in both. May be absent in some tapes. |

### Category C: Derived fields (compute from other fields)

| CDM Field | Table | Derivation Logic | Notes |
|-----------|-------|-----------------|-------|
| `credit_tier` | (not in CDM — add to enrichment) | If WA FICO > 750 → "prime". If WA FICO 620-750 → "near_prime". If WA FICO < 620 → "subprime". If WA FICO < 550 → "deep_subprime". | Pool-level metric, same for all rows. Compute from the tape's FICO distribution. |
| `issuer_type` | (not in CDM — add to enrichment) | If tape has ≤ 5 distinct vehicle_make values AND originator is OEM → "captive_oem". Else → "multi_brand". | Pool-level. |
| `parent_asset_id` | asset_core | Usually NULL. Only populated for split/rewritten contracts. | Leave NULL unless the tape explicitly has a parent reference. |

---

## Implementation: Post-Processing SQL Template

```sql
-- Run this AFTER harmonization, BEFORE Silver enrichment
-- Replace {values} with actuals for each deal

UPDATE {cdm_table} SET
  deal_name = '{deal_name}',
  deal_id = '{deal_id}',
  asset_class = '{asset_class}',
  asset_type = '{asset_type}',
  data_source_asset_subtype = COALESCE(data_source_asset_subtype, '{raw_asset_type_number}'),
  cutoff_date = '{cutoff_date}',
  source_system = '{source_system}',
  pipeline_run_id = CAST(CURRENT_TIMESTAMP() AS STRING),
  bronze_loaded_at = CAST(CURRENT_TIMESTAMP() AS STRING)
WHERE deal_name IS NULL OR deal_id IS NULL;

-- Fix loan/lease field name mismatches if not already mapped
UPDATE {cdm_table} SET
  as_of_date = COALESCE(as_of_date, reporting_period_end_date),
  reporting_period_begin_dt = COALESCE(reporting_period_begin_dt, reporting_period_begin_date)
WHERE as_of_date IS NULL;
```

---

## Instructions for Prophecy Agent

When harmonizing any new auto ABS tape to CDM v20, ALWAYS perform these steps after the field mapping is complete:

1. **Identify the deal** from `originatorName`, `assetTypeNumber`, filename, or user input. Check the Deal Catalog above for known deals.

2. **Set all Category A fields** as literal column values in the pipeline. These are constants — the same value for every row:
   - `deal_name` = full legal trust name
   - `deal_id` = SHELF-YEAR-SERIES format
   - `asset_class` = "auto_loan" or "auto_lease"
   - `asset_type` = "Loan" or "Lease"
   - `cutoff_date` = from prospectus or bucket config
   - `source_system` = "SEC_EDGAR_ABS_EE" (or as appropriate)
   - `pipeline_run_id` = CURRENT_TIMESTAMP()
   - `bronze_loaded_at` = CURRENT_TIMESTAMP()

3. **Verify Category B fields** mapped correctly. The most common failure is loan vs lease field name differences:
   - `reportingPeriodEndingDate` (loan) vs `reportingPeriodEndDate` (lease) → `as_of_date`
   - `primaryLoanServicerName` (loan) vs `primaryLeaseServicerName` (lease) → `servicer_name`
   - `reportingPeriodBeginningDate` (loan) vs `reportingPeriodBeginDate` (lease) → `reporting_period_begin_dt`

4. **Scan for NULLs** after harmonization: run `SELECT column_name, COUNT(*) as null_count FROM {table} WHERE {column} IS NULL GROUP BY 1` for each Category A and B field. If any are >0 for Category A fields, something is wrong — attempt 1 fix. If NULLs persist after 1 fix attempt, report which fields are NULL and stop.

5. **For new deals not in the catalog:** Ask the user for deal_name and deal_id, or derive from the prospectus PDF filename / SEC filing metadata.

---

## Shelf Abbreviation Reference

| Full Trust Name Pattern | Shelf | Asset Class |
|------------------------|-------|-------------|
| Santander Drive Auto Receivables Trust | SDART | auto_loan |
| GM Financial Consumer Automobile Receivables Trust | GMCAR | auto_loan |
| BMW Vehicle Owner Trust | BMWOT | auto_loan |
| Exeter Automobile Receivables Trust | EART | auto_loan |
| Ford Credit Auto Lease Trust | FCALT | auto_lease |
| BMW Vehicle Lease Trust | BMWLT | auto_lease |
| GM Financial Automobile Leasing Trust | GMALT | auto_lease |
| Toyota Auto Receivables Owner Trust | TAROT | auto_loan |
| Mercedes-Benz Auto Receivables Trust | MBART | auto_loan |
| Mercedes-Benz Auto Lease Trust | MBALT | auto_lease |
| CarMax Auto Owner Trust | CARMX | auto_loan |
| Ally Auto Receivables Trust | AART | auto_loan |
| Honda Auto Receivables Owner Trust | HAROT | auto_loan |
| Hyundai Auto Receivables Trust | HART | auto_loan |
| Capital One Prime Auto Finance Trust | COPAR | auto_loan |
| World Omni Auto Receivables Trust | WOART | auto_loan |
