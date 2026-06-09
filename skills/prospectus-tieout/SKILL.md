---
name: prospectus-tieout
version: 1.0
description: >
  Verifies a prospectus draft (PDF/Word/pasted text) against harmonized tape data.
  Reads every table in the document, queries the CDM tape for each number, flags
  mismatches with error type classification (digit swap, transposition, off-by-one,
  swapped labels, format mismatch). Writes a tie-out report to Attachments.
  Triggers: "tie out", "verify prospectus draft", "check this draft", "does the
  draft match", "prospectus QC", "collateral section review", "tie-out report".
---

# Prospectus Draft Tie-Out

Verify a prospectus draft against the harmonized tape. Catch typos before filing.

## When to Use

- Outside counsel sends a prospectus draft for review
- User uploads a PDF/Word doc and says "check the numbers"
- User pastes a table and says "does this match our data"
- Before SEC filing: final QC of all collateral-related numbers

## Workflow

1. **Read the document** — extract all tables containing numbers from the uploaded PDF/Word file
2. **Identify metrics** — map each cell to a known pool metric (balance, count, WA APR, FICO distribution, geographic, vehicle, term, YSOC, etc.)
3. **Query the tape** — run equivalent calculations against the harmonized CDM table
4. **Compare cell by cell** — check value accuracy AND format (decimal places, $ sign, % sign, comma formatting)
5. **Classify mismatches** — assign an error type to each mismatch
6. **Write report** — save tie-out report to Attachments

## Error Type Classification

| Error Type | Pattern | Example | Severity |
|---|---|---|---|
| Digit swap | Two non-adjacent digits exchanged | 65,867 → 65,687 | High |
| Digit transposition | Two adjacent digits exchanged | 5.68% → 5.86% | High |
| Off by 1 | Rounding difference | 771 → 772 | Medium |
| Swapped labels | Correct values assigned to wrong rows | New%↔Toyota% | High |
| Format mismatch | Value correct but wrong format | 5.68% → 5.7% or $1.99B → 1995353675 | Low |
| Missing row | Row in tape but not in draft | TX: 16.64% absent | Medium |
| Extra row | Row in draft but not in tape | Unknown entry | Medium |
| Arithmetic | Internal inconsistency | New+Used ≠ 100% | High |
| Stale value | Correct for a prior version of the tape | Balance from wrong cutoff date | Medium |

## Query Template

For pool summary verification, run against the harmonized tape:

```sql
SELECT
  COUNT(*) AS loan_count,
  SUM(primary_value) AS total_balance,
  ROUND(SUM(orig_loan_interest_rate * primary_value) / SUM(primary_value) * 100, 2) AS wa_apr,
  ROUND(SUM(CASE WHEN original_fico > 0 THEN original_fico * primary_value END)
    / NULLIF(SUM(CASE WHEN original_fico > 0 THEN primary_value END), 0), 0) AS wa_fico,
  MIN(original_fico) AS fico_min, MAX(original_fico) AS fico_max,
  MIN(orig_loan_interest_rate) * 100 AS apr_min, MAX(orig_loan_interest_rate) * 100 AS apr_max,
  ROUND(SUM(original_term_months * primary_value) / SUM(primary_value), 2) AS wa_orig_term,
  ROUND(SUM(remaining_amortization_term * primary_value) / SUM(primary_value), 2) AS wa_rem_term,
  ROUND(SUM(CASE WHEN new_used_flag = 'New' THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2) AS new_pct,
  ROUND(SUM(CASE WHEN new_used_flag = 'Used' THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2) AS used_pct
FROM {{ harmonized_table }}
```

For distribution tables, run the matching GROUP BY query and compare each bucket.

## Expected Deltas (NOT errors — do not flag as FAIL)

<important_rule>
These differences are expected and should be labeled EXPECTED_DELTA, not FAIL:

1. **Balance ~2% higher in tape** — tape uses period-start balance, prospectus uses cutoff date
2. **WA APR off by ~5bp** — same cause as balance
3. **WA Original Term off by ~1.5 months** — ABS-EE originalLoanTerm counts calendar months (includes both start and end months), prospectus counts scheduled payments. A 72-payment loan = 73-74 calendar months.
4. **Vehicle type CUV missing** — CDM has no CUV category, it's merged into SUV. Compare CUV+SUV combined.

For each EXPECTED_DELTA, explain WHY it differs. Don't just say "mismatch."
</important_rule>

## Checks to Perform

<important_rule>
Run ALL of these checks. Do not skip any. The agent must actively look for each issue type — don't just compare numbers, also verify internal logic.
</important_rule>

### A. Value Accuracy (compare draft to tape)
For each number in the draft, query the tape and compare:
- Exact match? → PASS
- Close but off? → Classify the error type (digit swap, transposition, off-by-one, etc.)
- Way off? → Likely wrong field or stale data

### B. Arithmetic Consistency (check the draft against itself)
These catch errors even WITHOUT querying the tape:
- **Percentage sums:** New% + Used% must = 100%. If not, a value was swapped or mistyped.
- **Category completeness:** Toyota% + Lexus% should = ~100% for a captive OEM. If way under, a make is missing.
- **Total rows:** Does the Total row match the sum of detail rows? (loan counts, balances, percentages)
- **Cross-table consistency:** Is the loan count the same in every table? Does Total Balance agree across sections?
- **Range sanity:** Does min ≤ average ≤ max? (e.g., min FICO ≤ WA FICO ≤ max FICO)

### C. Format Verification (Rich specifically asked about this)
- Decimal places: WA APR should be 2dp (5.68% not 5.7% or 5.679%)
- Dollar formatting: $1,995,353,675.63 (commas, 2 decimal places)
- Percentage formatting: consistent use of % sign
- Rounding convention: same rounding method throughout (round half-up vs truncate)
- Count formatting: whole numbers with commas (65,867 not 65867 or 65,867.00)

### D. Cross-Reference Checks
- Does the Pool Summary loan count match the FICO Distribution total?
- Does the Pool Summary balance match the Term Distribution total?
- If the same metric appears in multiple places, do all instances agree?
- Does the YSOC Required Rate in the text match the YSOC schedule assumptions?

## Report Format

```markdown
# Prospectus Draft Tie-Out Report
## Deal: {deal_id}
## Document: {filename}
## Date: {timestamp}

### Overall: {X errors found, Y expected deltas, Z verified OK}

### Errors Found
| # | Page/Section | Field | Draft Value | Tape Value | Error Type |
|---|---|---|---|---|---|
| 1 | Pool Summary | Number of Receivables | 65,687 | 65,867 | Digit Swap |
| 2 | Pool Summary | WA APR | 5.86% | 5.68% | Digit Transposition |
...

### Expected Deltas (No Action Needed)
| Field | Draft | Tape | Reason |
|---|---|---|---|
| Total Balance | $1,995.4M | $2,034.7M | Period-start vs cutoff |
...

### Internal Consistency Issues
| Issue | Detail |
|---|---|
| New + Used ≠ 100% | 82.08% + 12.04% = 94.12% |
...

### Verified OK ({N} values checked)
All other values matched within tolerance.
```

<important_rule>
After generating the tie-out report:
1. Write to `attachment/{deal_id}_tieout_report.md`
2. Call `update_files` immediately to sync to Prophecy's workspace
3. Verify the file exists by reading it back
4. If deleted, re-create and call `update_files` again

Without `update_files`, the report is invisible to the user.
</important_rule>

## Parameter Tracing (bonus capability)

When asked to verify a specific parameter (e.g., "find the YSOC threshold"), search the document for all occurrences and verify consistency:

- Find every mention of the parameter across the document
- Check that all mentions agree with each other
- Verify the parameter matches pipeline configuration
- Report: "Found 'Required Rate = 7.70%' on pages 22, 83, and 116. All consistent. Matches pipeline ysoc_threshold = 0.077."
