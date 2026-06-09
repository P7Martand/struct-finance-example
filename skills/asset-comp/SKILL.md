---
name: asset-comp
version: 3.0
description: >
  Manages the auto ABS asset comp table. Two input modes: harmonized CDM tape
  (any issuer) or SEC prospectus. Five operations: extract, add, compare, insight,
  research. Works for GMCAR, SDART, BMWOT, EART, TAOT, CALT, or any auto loan ABS.
  Triggers: "asset comp", "add to comp", "compare to other deals", "compare this tape",
  "extract comp", "insights on this deal", "write research note", "collateral analysis",
  "cross-deal comparison", "GMCAR comp", "download prospectus", "refresh comp".
---

# Asset Comp Skill v3.0

Manages the auto ABS collateral comparison table. Any issuer, any deal.

<important_rule>
This skill extracts data from TWO sources: (1) harmonized CDM tapes via SQL, and (2) SEC EDGAR prospectuses via parsing. All output must be traceable to a specific tape table or SEC filing. Never load or reference customer-provided comp spreadsheets.
</important_rule>

---

## Two Input Modes

| Mode | When to use | What you need | Precision |
|---|---|---|---|
| **Tape** | You have a harmonized/cracked CDM tape | DuckDB table or CSV in CDM format | Exact (loan-level) |
| **Prospectus** | You want public benchmarks without a tape | SEC filing (HTML/MHTML/PDF) or EDGAR URL | Reported (issuer disclosure) |

Both modes produce the same comp column format. Tape gives exact FICO/LTV ranges; prospectus gives Deal Size and Pricing Date. Use both together for the richest entry.

---

## Five Operations

| # | Operation | Modifies CSV? | Speed | Triggers |
|---|---|---|---|---|
| 1 | **extract** | No — preview | 5 sec | "extract comp", "pull comp metrics" |
| 2 | **add** | Yes (with confirmation) | 10 sec | "add to comp", "add this deal" |
| 3 | **compare** | No — read only | 2 sec | "compare to others", "side by side", "cross-deal" |
| 4 | **insight** | No — read only | 10 sec | "insights on this deal", "what stands out" |
| 5 | **research** | Yes (writes PDF) | 30 sec | "research note", "collateral analysis" |

---

## Data Tables

| File | Scope | When to update |
|---|---|---|
| `domain-packs/asset-comp/cross_deal_comp.csv` | All issuers — the cross-deal comp | Every new deal |
| `domain-packs/asset-comp/gmcar_history.csv` | GMCAR only — 37-deal trend | GMCAR deals only |

---

## Operation 1: EXTRACT

Compute all comp metrics. Preview only — does not modify the CSV.

### Mode: Tape (CDM)

<important_rule>
Input MUST be a cracked/harmonized tape in Auto-ABS CDM format. Original issuer tapes use different column names per issuer and cannot be used. If the user has an original tape:
"This tape needs to be harmonized to the Auto-ABS CDM first. Would you like to run the harmonization pipeline?"
</important_rule>

**Required CDM columns:** `primary_value`, `orig_loan_interest_rate` (decimal: 0.05=5%), `original_term_months`, `remaining_amortization_term`, `original_fico` (nullable), `orig_ltv` (ratio: 1.05=105%, nullable), `new_used_flag` ("New"/"Used" or "N"/"U"), `borrower_state` (2-letter), `vehicle_make` (string).

**Main query** (single SQL against CDM table):
```sql
SELECT
  CONCAT('$', FORMAT_NUMBER(SUM(primary_value), 2))           AS agg_balance,
  FORMAT_NUMBER(COUNT(*), 0)                                   AS loan_count,
  CONCAT('$', FORMAT_NUMBER(AVG(primary_value), 2))           AS avg_balance,
  CONCAT(ROUND(SUM(orig_loan_interest_rate * primary_value)
    / SUM(primary_value) * 100, 2), '%')                       AS wa_apr,
  ROUND(SUM(original_term_months * primary_value)
    / SUM(primary_value))                                      AS wa_oterm,
  ROUND(SUM(remaining_amortization_term * primary_value)
    / SUM(primary_value))                                      AS wa_rterm,
  GREATEST(0, ROUND(SUM(original_term_months * primary_value) / SUM(primary_value))
    - ROUND(SUM(remaining_amortization_term * primary_value) / SUM(primary_value)))
                                                               AS seasoning,
  ROUND(SUM(CASE WHEN original_fico IS NOT NULL THEN original_fico * primary_value END)
    / NULLIF(SUM(CASE WHEN original_fico IS NOT NULL THEN primary_value END), 0))
                                                               AS wa_fico,
  CONCAT(CAST(MIN(original_fico) AS STRING), ' - ', CAST(MAX(original_fico) AS STRING))
                                                               AS fico_range,
  CONCAT(ROUND(SUM(CASE WHEN orig_ltv IS NOT NULL THEN orig_ltv * primary_value END)
    / NULLIF(SUM(CASE WHEN orig_ltv IS NOT NULL THEN primary_value END), 0) * 100), '%')
                                                               AS wa_ltv,
  CONCAT(ROUND(MIN(orig_ltv) * 100, 2), '% - ', ROUND(MAX(orig_ltv) * 100, 2), '%')
                                                               AS ltv_range,
  CONCAT(ROUND(SUM(CASE WHEN new_used_flag IN ('New','N') THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2), '%')                       AS new_pct,
  CONCAT(ROUND(SUM(CASE WHEN new_used_flag IN ('Used','U') THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2), '%')                       AS used_pct,
  CONCAT(ROUND(SUM(CASE WHEN original_term_months > 60 THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2), '%')                       AS gt_60mo,
  CONCAT(ROUND(SUM(CASE WHEN original_term_months > 72 THEN primary_value ELSE 0 END)
    / SUM(primary_value) * 100, 2), '%')                       AS gt_72mo
FROM {{ table }}
```

**Geographic top 3** and **Vehicle Make top 3**: separate GROUP BY queries, sorted by `SUM(primary_value) DESC LIMIT 3`. Map `borrower_state` to full names via `domain-packs/reference-data/state_reference.csv`. Format: `"Texas: 17.07%"`.

**Field format reminders:** `orig_loan_interest_rate` is decimal (×100 for display). `orig_ltv` is ratio (×100 for display). `original_fico` and `orig_ltv` are nullable — use NULLIF pattern. If a field is entirely NULL, output `"NA"`.

### Mode: Prospectus

For prospectus parsing patterns per issuer (GMCAR, SDART, BMWOT, EART), read: `domain-packs/asset-comp/prospectus-extraction-reference.md`

Prospectus provides fields tapes don't have: Deal Size, Pricing Date, credit enhancement. But cannot provide exact FICO/LTV ranges (only bucket distributions).

### Column Mapping

| CSV Row | Tape? | Prospectus? | Notes |
|---|---|---|---|
| Source | — | — | `"Tape"`, `"Prospectus"`, or `"Tape + Prospectus"` |
| Pricing Date / Deal Size | ❌ | ✅ | Prospectus-only |
| Pool stats (balance, count, APR, terms) | ✅ | ✅ | |
| Geographic / Vehicle Make top 3 | ✅ | ✅ | |
| WA FICO / WA LTV | ✅ | ✅ | |
| FICO Range / LTV Range | ✅ exact | ❌ buckets only | Tape is more precise |
| New/Used %, >60mo %, >72mo % | ✅ | ✅ | |
| Credit enhancement / ECNL | ❌ | ✅ if disclosed | Often private |

---

## Operation 2: ADD

Extract (Op 1), then insert or merge into CSV.

**Which CSVs:** `cross_deal_comp.csv` always. Plus `gmcar_history.csv` if the deal is GMCAR.

### Merge Logic

<important_rule>
Before merging an existing entry, ALWAYS show a diff:

"This will update [DEAL] (currently Source: [old]). Changes:

  Metric              Current         New
  ─────────           ───────         ───
  WA FICO             777             779
  FICO Range          —               428 - 900
  Source              Prospectus      Tape + Prospectus

[N] fields change, [M] fields preserved. Proceed? [Yes / No]"

Do NOT merge without explicit user confirmation.
</important_rule>

**Rules:**
- New deal → insert as first column (most recent first)
- Existing deal, different source → merge (tape wins where both have data, prospectus-only fields preserved)
- Existing deal, same source → update with confirmation
- Source becomes `"Tape + Prospectus"` when both contribute

---

## Operation 3: COMPARE

Side-by-side table against peers. Read-only.

**Prerequisite:** Deal must be in the comp table. If not:
> "[Deal] isn't in the comp table yet. I need to extract and add it first. Do you have a harmonized tape or a prospectus?"

**Peer selection:**
- Default: all deals in `cross_deal_comp.csv`
- "compare to GMCAR" → filter to GMCAR columns
- "compare to prime deals" → filter by credit tier
- "compare to historical" → use `gmcar_history.csv` (GMCAR only)

---

## Operation 4: INSIGHT

Structured cross-deal comparison with investment thesis. ~30 seconds. Writes report to Attachments.

**Prerequisite:** Deal must be in comp table.

### Insight Report Structure (8 sections)

<important_rule>
Follow this exact structure. Each section must include a comparison table AND a specific insight with numbers. Do not skip sections or change the order.
</important_rule>

```markdown
# {deal_id} Cross-Deal Insights

## Executive Summary
One paragraph positioning the deal: size, credit tier, key differentiators.

## 1. Deal Size & Scale
Table: all deals by pool balance, loan count, avg balance.
Insight: granularity, mass-market vs luxury positioning.

## 2. Credit Quality Spectrum
Table: all deals ranked by WA FICO with APR and LTV.
Insight: where this deal sits on the credit spectrum, pricing vs credit quality.

## 3. Pricing Comparison
Table: all deals ranked by WA APR with spread to this deal.
Insight: relative value — is this deal priced tight or wide for its credit?

## 4. Term Extension Risk
Table: all deals by WA orig term, >60mo%, >72mo%.
Insight: term concentration vs peers, risk implications.

## 5. Seasoning
Table: all deals by seasoning and WA remaining term.
Insight: credit visibility, early payment shock survival.

## 6. Geographic Concentration
Table: top state per deal with concentration %.
Insight: single-state risk, economic exposure.

## 7. Vehicle Mix
Table: new%, top make per deal.
Insight: captive vs multi-brand, new vs used implications.

## 8. Investment Thesis
Table: positives vs risks with specific metrics.
Include a "Relative Value Call" comparing to the 2 closest peers.
```

### Output

<important_rule>
After generating the insight report:
1. Write to `attachment/{deal_id}_cross_deal_insights.md`
2. Call `update_files` immediately to sync
3. Verify the file exists by reading it back
4. If deleted, re-create and call `update_files` again
</important_rule>

### Data Source

Query the comp table (`cross_deal_comp.csv` and/or `gmcar_history.csv`) for peer data. Query the harmonized tape for any additional metrics not in the comp table.

---

## Operation 5: RESEARCH

Full collateral analysis PDF. ~30 seconds.

**Prerequisite:** Deal in comp table, ideally with tape-sourced data.

**Template:** Follow `domain-packs/asset-comp/research-template.md` (10 sections: Executive Summary through Appendix).

<important_rule>
After generating the research note:
1. Write PDF to `attachment/[deal_name]_collateral_analysis.pdf`
2. Call `update_files` immediately to sync to Prophecy's workspace
3. Verify the file exists by reading it back — Prophecy may delete untracked files
4. If deleted, re-create and call `update_files` again
5. Tell user: "Research note saved. Please sync the project to ensure the file is tracked."
Do NOT skip the verify step.
</important_rule>

---

## Routing Dependencies

```
"extract comp from tape"        → Op 1 (extract). Preview. Done.
"add TAOT to comp"              → Op 1 (extract) → Op 2 (add + confirm). Done.
"compare TAOT to others"        → Check table → Op 3 (compare). Or redirect to add first.
"insights on TAOT"              → Check table → Op 4 (insight). Or redirect to add first.
"research note on TAOT"         → Check table → Op 5 (research PDF). Or redirect to add first.
"compare this tape to others"   → Op 1 → Op 2 → Op 3. Full chain.
"download latest prospectus"    → Prospectus mode. See prospectus-extraction-reference.md.
"refresh GMCAR comp"            → Prospectus mode → Op 2 (overwrite).
"show me past GMCAR deals"      → Op 3 using gmcar_history.csv. No extraction needed.
```

---

## Pipeline Integration

Updated CSVs feed a Prophecy Asset Comp pipeline → Analysis dashboard.
After CSV update:
1. Save to `domain-packs/asset-comp/` (version control)
2. Save to pipeline input location (Prophecy picks it up)
3. Pipeline reads CSV → formats → dashboard refreshes
