---
name: validation
version: 2.1
description: >
  Use when the user wants to validate pipeline output against prospectus benchmarks.
  Triggers include: "validate", "check against prospectus", "benchmark comparison",
  "delta check", "are these numbers right", "compare to prospectus", "run validation",
  "check the strats", "how close are we". Works at Gold layer (post-transformation).
  Requires: gold_strats_distributions output + {deal_id}_prospectus_benchmark.csv from
  the Prospectus Bucket Extractor skill v2.1.
---

# Pipeline Validation Skill v2.1

Compares Gold strats pipeline output against prospectus benchmark values extracted by the Prospectus Bucket Extractor skill v2.1. Produces a structured validation report with per-bucket verdicts.

<important_rule>Before executing any steps, create a task plan: (1) Run sanity checks, (2) Load benchmark, (3) Run comparison SQL, (4) Generate summary statistics, (5) WRITE report file and delta CSV using Write tool, (6) Call update_files to persist. Do NOT describe results in chat without writing the files.</important_rule>

---

## Inputs

| Input | Source | Required? |
|-------|--------|-----------|
| `gold_strats_distributions` | Pipeline output (spec v15, Section 3) | Yes |
| `{deal_id}_prospectus_benchmark.csv` | Extractor skill v2.1 output | Yes |
| `gold_composition_summary` | Pipeline output (spec v15, Section 4) | Optional — for WA metric validation |

If the benchmark CSV doesn't exist, STOP and tell the user to run the Prospectus Bucket Extractor first.

---

## Step 1: Sanity Checks (run first, before any comparison)

These verify the pipeline output is internally consistent. If any fail, attempt to fix (max 1 attempt). If still failing, report which checks failed and stop — do NOT proceed to benchmarks.

```sql
-- 1a. Every table_id sums to the same loan count
SELECT table_id,
       SUM(number_of_contracts) AS total_contracts
FROM gold_strats_distributions
WHERE is_total_row = FALSE
GROUP BY table_id;
-- EXPECT: All rows show the same number

-- 1b. Every table_id sums to ~100% of balance
SELECT table_id,
       ROUND(SUM(pct_aggregate_principal_balance), 2) AS pct_sum
FROM gold_strats_distributions
WHERE is_total_row = FALSE
GROUP BY table_id;
-- EXPECT: Each row between 99.50 and 100.50

-- 1c. No NULL bucket labels
SELECT table_id,
       COUNT(*) AS null_buckets
FROM gold_strats_distributions
WHERE is_total_row = FALSE AND bucket_label IS NULL
GROUP BY table_id;
-- EXPECT: 0 rows returned

-- 1d. Distribution count matches expected
SELECT COUNT(DISTINCT table_id) AS dist_count
FROM gold_strats_distributions;
-- EXPECT: 15 (loan) or 18 (lease)
```

**If any sanity check fails, do NOT proceed to benchmark comparison.** Attempt 1 fix. If still failing after 1 fix, report and stop.

---

## Step 2: Load Benchmark Data

```sql
-- Register the benchmark CSV as a seed or source
-- File: attachment/{deal_id}_prospectus_benchmark.csv
-- Schema:
--   deal_id, table_id, bucket_label, bucket_sort_order,
--   prospectus_count, prospectus_pct_count,
--   prospectus_balance, prospectus_pct_balance,
--   column_structure, is_total_row, flag

SELECT * FROM {benchmark_table}
WHERE is_total_row = FALSE
ORDER BY table_id, bucket_sort_order;
```

---

## Step 3: Build the Validation Model

### Model: `gold_validation_deltas`

```sql
SELECT
    b.deal_id,
    b.table_id,
    b.bucket_label,
    b.bucket_sort_order,
    b.column_structure,
    b.flag,

    -- Benchmark values
    b.prospectus_pct_balance     AS benchmark_pct_balance,
    b.prospectus_count           AS benchmark_count,
    b.prospectus_pct_count       AS benchmark_pct_count,
    b.prospectus_balance         AS benchmark_balance,

    -- Pipeline values
    p.pct_aggregate_principal_balance  AS pipeline_pct_balance,
    p.number_of_contracts              AS pipeline_count,
    p.pct_total_number_of_contracts    AS pipeline_pct_count,
    p.aggregate_principal_balance      AS pipeline_balance,

    -- Deltas
    ROUND(p.pct_aggregate_principal_balance - b.prospectus_pct_balance, 3)
        AS delta_pct_balance,

    CASE
        WHEN b.prospectus_count IS NOT NULL
        THEN CAST(p.number_of_contracts AS INT) - CAST(b.prospectus_count AS INT)
        ELSE NULL
    END AS delta_count,

    -- Verdict
    CASE
        -- Flagged tables: auto-skip
        WHEN b.flag = 'ISSUER_PROPRIETARY'
            THEN 'SKIP_PROPRIETARY'
        WHEN b.flag = 'NOT_REPRODUCIBLE'
            THEN 'SKIP_NOT_REPRODUCIBLE'

        -- No pipeline data for this benchmark bucket
        WHEN p.pct_aggregate_principal_balance IS NULL
            THEN 'FAIL_MISSING'

        -- Percentage comparison (always available)
        WHEN ABS(p.pct_aggregate_principal_balance - b.prospectus_pct_balance) <= 0.50
            THEN 'PASS'
        WHEN ABS(p.pct_aggregate_principal_balance - b.prospectus_pct_balance) <= 1.00
            THEN 'EXPECTED_DELTA'

        -- Wider tolerance for cutoff-date variance
        WHEN ABS(p.pct_aggregate_principal_balance - b.prospectus_pct_balance) <= 3.00
            THEN 'EXPECTED_DELTA'

        ELSE 'FAIL'
    END AS verdict

FROM {benchmark_table} AS b
LEFT JOIN gold_strats_distributions AS p
    ON  b.table_id = p.table_id
    AND UPPER(TRIM(b.bucket_label)) = UPPER(TRIM(p.bucket_label))
    AND p.is_total_row = FALSE
WHERE b.is_total_row = FALSE
ORDER BY b.table_id, b.bucket_sort_order;
```

---

## Step 4: Verdict Framework

### Verdict Definitions

| Verdict | Meaning | Action |
|---------|---------|--------|
| `PASS` | Pipeline within ±0.50pp of prospectus | None |
| `EXPECTED_DELTA` | Pipeline within ±3.00pp — likely cutoff-date variance | Note in report, no action needed |
| `FAIL` | Pipeline differs by >3.00pp | Investigate — check bucket boundaries, data mapping, or field transforms |
| `FAIL_MISSING` | Benchmark bucket exists but pipeline didn't produce it | Check bucket config CASE statement |
| `SKIP_PROPRIETARY` | Flagged as issuer-proprietary (e.g., Loan Funded Score) | Cannot validate — not in SEC tape |
| `SKIP_NOT_REPRODUCIBLE` | Flagged as not reproducible (e.g., Original Mileage for SDART) | Field not available in tape |
| `NO_BENCHMARK` | Pipeline produced data but no benchmark row exists | Informational — ad-hoc distribution with no prospectus table |

### Tolerance Thresholds

| Metric | PASS | EXPECTED_DELTA | FAIL |
|--------|------|----------------|------|
| % of balance (per bucket) | ±0.50pp | ±3.00pp | >3.00pp |
| Loan count (per bucket) | Exact | ≤5 difference | >5 in multiple buckets |
| Total loan count (pool) | Exact | — | Any difference |
| WA APR | ±0.05 | ±0.10 | >0.10 |
| WA Original Term | ±1 month | ±2 months | >2 months |
| WA LTV | ±0.50pp | ±1.00pp | >1.00pp |
| WA FICO | ±5 points | ±10 points | >10 points |
| Dollar amounts (absolute) | N/A | Same rank order | Rank changes or >5% delta |

### Column Structure Handling

The benchmark CSV's `column_structure` field determines what comparisons are possible:

| column_structure | Compare % balance | Compare counts | Compare $ amounts |
|-----------------|:-:|:-:|:-:|
| `standard_4col` | ✅ | ✅ | ✅ |
| `pct_only` | ✅ | ❌ (not published) | ❌ (not published) |
| `ford_7col` | ✅ (sec_value %) | ✅ | ✅ (multiple $ columns) |

When `column_structure = 'pct_only'`, only compare `pct_aggregate_principal_balance`. Do NOT flag missing counts as failures.

---

## Step 5: Cutoff Date Variance

Prospectus and SEC tape often use different cutoff dates (1-2 months apart). This is **expected** and not a pipeline bug:

| Effect | Typical Magnitude | Verdict |
|--------|------------------|---------|
| Dollar amounts shift | 2-3% (normal amortization) | EXPECTED_DELTA |
| Loan counts | Exact (same pool) | Should be PASS |
| Percentages shift slightly | ±0.5pp | EXPECTED_DELTA |
| Weighted averages shift | Small (different balance weights) | EXPECTED_DELTA |
| Rank order preserved | Yes (top states, top models stay top) | Key validation check |

---

## Step 6: Known Limitations (classify as EXPECTED_DELTA)

| Limitation | Affected Distributions | Notes |
|-----------|----------------------|-------|
| Powertrain enrichment gaps | `powertrain` | Models not in powertrain_reference.csv default to ICE. Verify BEV+HEV+PHEV combined totals are close. |
| CUV/SUV split ambiguity | `vehicle_segment` | Models not in vehicle_segment_reference.csv fall back to vehicle_type code. Verify CUV+SUV combined total matches. |
| Vehicle model name variants | `vehicle_model` | Tape may say "EQUINOX - EV" while prospectus says "Equinox EV". Verify combined totals by make. |
| Geographic "Other" threshold | `geographic` | Prospectus may group states below 1% differently. Compare top 10 states only. |
| Bucket boundary edge cases | All bucketed distributions | "800-849" in prospectus vs pipeline rounding at exact boundaries. Off-by-one in adjacent buckets. |

---

## Step 7: Generate Report

<important_rule>You MUST write the validation report to attachment/{deal_id}_validation_report.md and the delta CSV to attachment/{deal_id}_validation_deltas.csv using the Write tool, then call update_files. Describing results in chat without writing files is a failure.</important_rule>

### Summary Statistics

```sql
-- Overall verdict distribution
SELECT
    verdict,
    COUNT(*) AS bucket_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 1) AS pct
FROM gold_validation_deltas
GROUP BY verdict
ORDER BY
    CASE verdict
        WHEN 'PASS' THEN 1
        WHEN 'EXPECTED_DELTA' THEN 2
        WHEN 'FAIL' THEN 3
        WHEN 'FAIL_MISSING' THEN 4
        WHEN 'SKIP_PROPRIETARY' THEN 5
        WHEN 'SKIP_NOT_REPRODUCIBLE' THEN 6
        WHEN 'NO_BENCHMARK' THEN 7
    END;

-- Worst offenders (largest deltas)
SELECT table_id, bucket_label, benchmark_pct_balance, pipeline_pct_balance,
       delta_pct_balance, verdict
FROM gold_validation_deltas
WHERE verdict IN ('FAIL', 'FAIL_MISSING')
ORDER BY ABS(delta_pct_balance) DESC
LIMIT 20;

-- Per-distribution pass rate
SELECT
    table_id,
    COUNT(*) AS total_buckets,
    SUM(CASE WHEN verdict = 'PASS' THEN 1 ELSE 0 END) AS pass_count,
    SUM(CASE WHEN verdict LIKE 'FAIL%' THEN 1 ELSE 0 END) AS fail_count,
    ROUND(SUM(CASE WHEN verdict = 'PASS' THEN 1 ELSE 0 END) * 100.0 / COUNT(*), 0)
        AS pass_rate_pct
FROM gold_validation_deltas
WHERE verdict NOT LIKE 'SKIP%'
GROUP BY table_id
ORDER BY pass_rate_pct ASC;
```

### Report Format

```markdown
# Validation Report: {deal_id}
## Date: {timestamp}
## Pipeline: gold_strats_distributions (spec v15)
## Benchmark: {deal_id}_prospectus_benchmark.csv (extractor v2.1)

### Overall Result: {PASS / PASS_WITH_DELTAS / NEEDS_REVIEW}

| Verdict | Buckets | % |
|---------|---------|---|
| PASS | {n} | {pct}% |
| EXPECTED_DELTA | {n} | {pct}% |
| FAIL | {n} | {pct}% |
| SKIP | {n} | {pct}% |

### Pool Totals
- Pipeline: {count} contracts, ${balance}
- Prospectus: {count} contracts, ${balance}
- Delta: {delta_count} contracts, {delta_pct}% balance

### Per-Distribution Results
(table for each distribution with pass/fail counts)

### Failures Requiring Investigation
(list of FAIL rows with deltas)

### Expected Deltas (no action needed)
(list of EXPECTED_DELTA rows with explanations)

### Skipped (not reproducible)
(list of SKIP rows with reasons)
```

### Overall Result Logic

| Condition | Overall Result |
|-----------|---------------|
| 0 FAILs, 0 EXPECTED_DELTAs | **PASS** |
| 0 FAILs, ≥1 EXPECTED_DELTA | **PASS_WITH_DELTAS** |
| 1-3 FAILs, all in same distribution | **NEEDS_REVIEW** (likely bucket boundary issue) |
| >3 FAILs across multiple distributions | **NEEDS_REVIEW** (likely data mapping issue) |

---

## Step 8: Composition Summary Validation (Optional)

If `gold_composition_summary` is available, validate weighted-average metrics:

```sql
SELECT
    metric_name,
    composition_value AS pipeline_value,
    prospectus_value AS benchmark_value,
    ABS(composition_value - prospectus_value) AS delta,
    CASE
        WHEN metric_name LIKE '%FICO%'
            AND ABS(composition_value - prospectus_value) <= 5 THEN 'PASS'
        WHEN metric_name LIKE '%FICO%'
            AND ABS(composition_value - prospectus_value) <= 10 THEN 'EXPECTED_DELTA'
        WHEN metric_name LIKE '%APR%'
            AND ABS(composition_value - prospectus_value) <= 0.05 THEN 'PASS'
        WHEN metric_name LIKE '%APR%'
            AND ABS(composition_value - prospectus_value) <= 0.10 THEN 'EXPECTED_DELTA'
        WHEN metric_name LIKE '%LTV%'
            AND ABS(composition_value - prospectus_value) <= 0.50 THEN 'PASS'
        WHEN metric_name LIKE '%LTV%'
            AND ABS(composition_value - prospectus_value) <= 1.00 THEN 'EXPECTED_DELTA'
        ELSE 'FAIL'
    END AS verdict
FROM {composition_comparison};
```

---

## Output Persistence (CRITICAL)

### Write Protocol
1. **Write validation report** using the Write tool.
2. **Write gold_validation_deltas output** as CSV for audit trail.
3. **Call `update_files` immediately** to sync to Prophecy's workspace.

### Output Locations

| Output | Location |
|--------|----------|
| Validation report | `attachment/{deal_id}_validation_report.md` |
| Delta CSV | `attachment/{deal_id}_validation_deltas.csv` |

### Anti-Patterns
- ❌ Describing results in chat without writing the report file
- ❌ Writing files without calling `update_files`

---

## Appendix: Distribution table_id Reference

All 18 possible table_ids (from spec v15):

| table_id | Frequency | Benchmark Expected? |
|----------|-----------|-------------------|
| `credit_score` | 7/7 | Always |
| `original_term` | 7/7 | Always |
| `geographic` | 7/7 | Always |
| `apr` | 4/4 loan | Always for loans |
| `powertrain` | 5/7 | Captive OEM only |
| `vehicle_make` | 5/7 | Multi-brand deals |
| `vehicle_model` | 4/7 | Captive OEM only |
| `ltv` | 4/7 | When published |
| `remaining_term` | 4/7 | When published |
| `vehicle_segment` | 3/7 | When published |
| `curr_principal_balance` | 3/7 | When published |
| `model_year` | 2/7 | Subprime only |
| `origination_vintage` | 2/7 | When published |
| `orig_amount_financed` | 1/7 | Rare |
| `orig_mileage` | 1/7 | NOT_REPRODUCIBLE |
| `termination_calendar` | 3/3 lease | Always for leases |
| `pti` | 1/3 lease | FCALT only |
| `origination_year_vehicle_type` | 1/3 lease | FCALT only |
