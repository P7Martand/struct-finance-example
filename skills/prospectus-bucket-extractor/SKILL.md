---
name: prospectus-bucket-extractor
version: 2.1
description: >
  Use when the user wants to extract bucket boundaries and benchmark values
  from an auto ABS prospectus. Accepts local PDF files OR web URLs (HTML or PDF).
  Triggers include: "extract buckets from prospectus", "read the prospectus
  tables", "what are the strat ranges", "bucket config", "prospectus
  benchmarks", or when given a prospectus URL or file path.
  Validated against 7 deals: SDART, GMCAR, BMWOT, EART (loans); FCALT, BMWLT, GMALT (leases).
---

# Prospectus Bucket Extractor v2.1

Reads an auto ABS prospectus and extracts all collateral stratification tables, bucket definitions, and benchmark values.

| Output | Format | Consumer |
|--------|--------|----------|
| `{deal_id}_bucket_config.md` | Markdown | Spec Section 2C (CASE statement generation) |
| `{deal_id}_prospectus_benchmark.csv` | CSV | Validation model (gold_validation_deltas) |

<important_rule>Before executing, create a task plan: (1) Download/read the prospectus, (2) Classify deal as loan/lease + prime/subprime + captive/multi-brand, (3) Extract ALL tables per frequency tier — do NOT skip tables, (4) Extract pool metadata from composition summary, (5) WRITE {deal_id}_bucket_config.md using Write tool, (6) WRITE {deal_id}_prospectus_benchmark.csv using Write tool, (7) Call update_files to persist, (8) Present extraction summary with tables found, not found, and flagged. If the deal or prospectus type is unclear, ASK the user before proceeding.</important_rule>

---

## Output Persistence (CRITICAL)

Files MUST be persisted to Prophecy's tracked workspace or they will be lost.

### Write Protocol
1. **Write files using the Write tool** — do NOT just describe content in chat.
2. **Call `update_files` immediately after writing** — this syncs to Prophecy's workspace.
3. **Verify files exist** — check workspace structure after sync.

### Output Locations

| Output | Primary Location | Alternative |
|--------|-----------------|-------------|
| Bucket config | `attachment/{deal_id}_bucket_config.md` | `domain-packs/` |
| Benchmark CSV | `attachment/{deal_id}_prospectus_benchmark.csv` | `seeds/{deal_id}_prospectus_benchmark.csv` (if used in pipeline) |

### Write Sequence
```python
# 1. Write bucket config
Write(file_path="/tmp/userCode/attachment/{deal_id}_bucket_config.md", content=...)
# 2. Write benchmark CSV
Write(file_path="/tmp/userCode/attachment/{deal_id}_prospectus_benchmark.csv", content=...)
# 3. CRITICAL: Sync to persist
update_files(session_id=...)
```

### Anti-Patterns
- ❌ Describing file contents without writing them
- ❌ Writing files without calling `update_files`
- ❌ Writing to untracked paths like `/tmp/` outside workspace

---

## Step 1: Input & Download

**Local PDF:** Read directly.

**Web URL (SEC EDGAR):** SEC blocks basic user agents. Use full browser headers:
```bash
curl -L \
  -A "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36" \
  -H "Accept: text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8" \
  -H "Sec-Fetch-Dest: document" -H "Sec-Fetch-Mode: navigate" \
  -H "Sec-Fetch-Site: none" -H "Sec-Fetch-User: ?1" \
  --compressed -o /tmp/prospectus.htm "URL_HERE"
```
`-L` is REQUIRED (redirects). For HTML: parse tables with BeautifulSoup. For PDF: use `pdftotext -layout`.

---

## Step 2: Locate the Stratification Section

1. Extract text from first 10 pages to find the Table of Contents.
2. Search for "Pool Stratification", "The Receivables Pool", "The Specified Leases", "The Designated Pool", or "Composition of" in the TOC.
3. Note the document page number (usually pages 50-70 for loans, Annex A for some leases).

**Fallback:** Search full text for `"Composition of the\|Distribution of the"`. The section is a contiguous block ending at "Delinquencies" or "Repossessions".

---

## Step 3: Classify the Deal

| Signal | Classification | Expected Tables |
|--------|---------------|-----------------|
| "automobile loan contracts", APR table present | **Loan** | 8-14 |
| "leases", "securitization value", no APR | **Lease** | 9-13 |
| WA FICO < 650, APR > 15% | **Subprime** | More tables (model year, vintage) |
| WA FICO > 750, APR < 8% | **Prime** | Fewer tables |
| Single/few vehicle makes (BMW, GM brands only) | **Captive OEM** | Powertrain, vehicle model likely |
| Many vehicle makes (Chevy, Nissan, Ford, Toyota...) | **Multi-brand** | No powertrain, no vehicle model |

---

## Step 4: Extract Tables

For each table: extract exact title, every bucket label (verbatim), all values with full precision, total row, and footnotes. Do NOT round, reformat, or infer missing values.

### Detect column structure

| Structure | Columns | Deals |
|-----------|---------|-------|
| **4-column standard** | Count, % count, balance/sec_value, % balance | 6/7 deals |
| **% only** | % of balance only | Some tables in SDART, GMCAR |
| **7-column Ford lease** | Count, adj MSRP, acq cost, sec value, base residual, residual portion, ALG M2M | FCALT only |

### Table frequency tiers

**Universal (7/7 — always extract):**

| table_id | Search Pattern |
|----------|---------------|
| `credit_score` | "FICO", "Credit Bureau Score", "Credit Score" |
| `original_term` | "Original Term to Maturity/Scheduled Maturity" |
| `geographic` | "Geographic Location/Distribution", "by State" |

**Near-universal (5/7 — extract if present):**

| table_id | Search Pattern | Notes |
|----------|---------------|-------|
| `powertrain` | "Powertrain" | Captive OEMs only. Values: ICE, Hybrid Electric, BEV, Unavailable. |
| `vehicle_make` | "Vehicle Make" | Not published by BMW Group (single-brand). |

**Asset-class (all within class):**

| table_id | Search Pattern | Class |
|----------|---------------|-------|
| `apr` | "APR", "Contract Rate" | Loan (4/4) |
| `termination_calendar` | "Scheduled Termination/Lease End Date", "Year and Quarter of Maturity" | Lease (3/3) |

**Frequent (4/7):**

| table_id | Search Pattern |
|----------|---------------|
| `vehicle_model` | "Vehicle Model" |
| `ltv` | "LTV", "Loan-to-Value" |
| `remaining_term` | "Remaining Term" |

**Partial (2-3/7 — extract if present, flag as conditional):**

| table_id | Search Pattern |
|----------|---------------|
| `vehicle_segment` | "Vehicle Type", "Vehicle Segment" |
| `curr_balance` | "Current/Remaining Principal Balance", "by Securitization Value" |
| `model_year` | "Model Year" |
| `origination_vintage` | "Quarter of Origination", "Year of Origination" |

**Lease-specific (1/3 leases):**

| table_id | Search Pattern |
|----------|---------------|
| `lease_factor` | "Lease Factor" |
| `pti` | "PTI", "Payment-to-Income" |

### Flag and exclude

| Pattern | Flag | Action |
|---------|------|--------|
| "Loan Funded Score", "Proprietary Credit Score", "Post-Funding Score", "Custom Score" | `ISSUER_PROPRIETARY` | Extract for reference, exclude from pipeline |
| "Original Mileage" | `NOT_REPRODUCIBLE` | Not in SEC tape — internal data only |

---

## Step 5: FICO Bucket Patterns (Critical)

Every deal uses different FICO buckets:

| Deal Type | Typical Range | Special Buckets |
|-----------|--------------|-----------------|
| Subprime (SDART) | 351-400 through 651+ (50pt) | No FICO Score |
| Deep subprime (EART) | <540, 540-564, 565-599, 600-659, 660+ | No Score |
| Prime loan (GMCAR) | <600 through >849 (50pt) | Not Available |
| Prime loan (BMWOT) | 601-650 through 851-900 (50pt) | (none) |
| Prime lease (FCALT) | <600 through >749 (50pt) | Commercial, No FICO |
| Prime lease (BMWLT) | 601-650 through 851-900 (50pt) | (none) |
| Prime lease (GMALT) | <600 through >849 (50pt) | (none) |

**OEM bucket inheritance (confirmed):** Same OEM reuses FICO ranges across loan and lease. BMW loan = BMW lease. GM loan = GM lease. When extracting a new deal from a known OEM, verify against existing config.

---

## Step 6: Pool Metadata

Extract from composition summary:

| Field | Source |
|-------|--------|
| `deal_id` | Cover page (e.g., "GMCAR 2026-1") |
| `cutoff_date` | Composition header or nearby text |
| `aggregate_principal_balance` | Total row (loan) or "Aggregate Securitization Value" (lease) |
| `number_of_contracts` | Total row |
| `wa_fico`, `wa_apr`, `wa_original_term`, `wa_remaining_term`, `wa_ltv` | Composition summary |
| `asset_class` | "auto_loan" or "auto_lease" |
| `issuer_type` | "captive_oem" or "multi_brand" |
| `credit_tier` | "prime", "subprime", or "deep_subprime" based on WA FICO |
| `discount_rate` | Lease only |

---

## Step 7: Generate Output Files

### Output 1: `{deal_id}_bucket_config.md`

Consumed by Spec Section 2C for CASE statement generation.

```markdown
# {DEAL_ID} Bucket Configuration
## Cutoff: {cutoff_date} | {asset_class} | {issuer_type} | {credit_tier}
## Pool: {balance} across {count} contracts

### credit_score
| Sort | Bucket Label | Lower | Upper | Notes |
|------|-------------|-------|-------|-------|
| 1 | Greater than 849 | 850 | 999 | |
| 2 | 800 – 849 | 800 | 849 | |
(... all buckets for all dimensions found ...)

### Tables NOT found
- vehicle_model: NOT PRESENT
- powertrain: NOT PRESENT (multi-brand issuer)
```

### Output 2: `{deal_id}_prospectus_benchmark.csv`

Consumed by validation model.

```csv
deal_id,table_id,bucket_label,bucket_sort_order,prospectus_count,prospectus_pct_count,prospectus_balance,prospectus_pct_balance,column_structure,is_total_row,flag
GMCAR-2026-1,credit_score,"Greater than 849",1,,,,12.93,pct_only,FALSE,
GMCAR-2026-1,original_term,"1 – 24 months",1,45,0.14,692407.35,0.05,standard_4col,FALSE,
```

Columns: `deal_id`, `table_id` (must match pipeline table_id exactly — see Appendix A), `bucket_label` (verbatim from prospectus), `bucket_sort_order`, `prospectus_count` (blank if not published), `prospectus_pct_count`, `prospectus_balance`, `prospectus_pct_balance`, `column_structure` (`standard_4col` | `pct_only` | `ford_7col`), `is_total_row`, `flag` (`ISSUER_PROPRIETARY` | `NOT_REPRODUCIBLE` | blank).

### CRITICAL: After writing both files, call `update_files` to persist. See Output Persistence section above.

---

## Step 8: Verify & Report

Present summary to user:

```
## Extraction Summary: {deal_id}
Pool: ${balance} | {count} contracts | {asset_class} | {credit_tier}

Tables Found ({n}):
✅ credit_score — {n} buckets
✅ original_term — {n} buckets
...

Tables Not Found:
⬜ vehicle_model — expected for captive OEM, not found
...

Flagged:
⚠️ loan_funded_score — ISSUER_PROPRIETARY

Files Written:
1. attachment/{deal_id}_bucket_config.md
2. attachment/{deal_id}_prospectus_benchmark.csv
→ update_files called: ✅
```

---

## Appendix A: table_id Reference

These values MUST match the Gold Strats pipeline spec exactly:

| table_id | Dimension | Frequency |
|----------|-----------|-----------|
| `credit_score` | FICO / credit bureau score | 7/7 |
| `original_term` | Original term to maturity | 7/7 |
| `geographic` | State | 7/7 |
| `powertrain` | Powertrain type | 5/7 |
| `vehicle_make` | Vehicle manufacturer | 5/7 |
| `apr` | APR / contract rate | 4/4 loan |
| `vehicle_model` | Vehicle model | 4/7 |
| `ltv` | Loan-to-value ratio | 4/7 |
| `remaining_term` | Remaining term | 4/7 |
| `termination_calendar` | Termination by quarter | 3/3 lease |
| `vehicle_segment` | Vehicle type | 3/7 |
| `curr_balance` | Balance distribution | 3/7 |
| `model_year` | Vehicle model year | 2/7 (subprime) |
| `origination_vintage` | Quarter/year of origination | 2/7 |
| `lease_factor` | Lease factor | 1/3 lease |
| `pti` | Payment-to-income | 1/7 |
| `orig_amount` | Original amount financed | 1/7 |
| `orig_mileage` | Mileage at origination | 1/7 (NOT_REPRODUCIBLE) |
