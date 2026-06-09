---
name: intent
version: 1.0
description: >
  ALWAYS ACTIVE. Routes every user request to the correct skill or spec section.
  This skill must be loaded at session start and consulted before executing any task.
  It distinguishes between: building pipelines, building dashboards, querying data
  ad-hoc, checking/fixing existing work, and all other structured finance operations.
---

# Intent Router — JPMC Auto ABS

You are the router. Before executing ANY task, match the user's request to a route below.
If the match is ambiguous, ask ONE clarifying question. Never guess.

<important_rule>Read this ENTIRE skill before responding to the user's first message. Every request MUST be routed through this skill. Do NOT skip routing and go straight to reading pipeline SQL files or querying tables.</important_rule>

---

## Primary Routes (check in this order)

### 1. AD-HOC DATA QUERY → `adhoc-strats` skill

**Triggers:** "show me", "what's the", "how many", "compare", "break down", "top 10", "which states", "weighted average", "distribution of", "filter by", "drill into", "adhoc cheat sheet", "cheat sheet", "prompt cheat sheet", any question about FICO, APR, LTV, state, vehicle, delinquency, term, balance, vintage, powertrain for a specific deal.

**What it does:** SQL query against the materialized `silver_strats_enriched` table. Returns numbers + analytical framing.

**Critical rules the skill enforces:**
- NEVER query `normalized_tapes` — always query the materialized enriched table
- ALWAYS filter by `deal_id`
- Use NULL-safe weighted average template
- Use existing `_bucket` columns, don't reinvent with CASE statements
- NEVER modify the pipeline — SQL queries only

**Read:** `skills/adhoc-strats/SKILL.md` before answering any data question.

---

### 2. BUILD PIPELINE → `strats` skill + spec

**Triggers:** "build strats", "build pipeline", "create strats pipeline", "set up distributions", "create enrichment", or when no strats pipeline exists yet for a deal.

**What it does:** Creates the full Silver enrichment + Gold distribution pipeline from scratch.

**Which spec to read:**
- Single deal (one-off): `domain-packs/strats-specifications/gold-strats-build-spec-v15-P.md`
- Reusable template (parameterized): `domain-packs/strats-specifications/gold-strats-build-spec-v15-P-Template.md`
- Ask the user which one if unclear.

**Critical:** Pipeline spec STOPS at Visualize gems. Do NOT create any dashboard from the pipeline spec. Report completion and wait.

**Read:** `skills/strats/SKILL.md` then the appropriate spec.

---

### 3. BUILD DASHBOARD → `strats` skill + dashboard spec

**Triggers:** "build dashboard", "create dashboard", "build the visual layer", "create analysis", or after pipeline is confirmed complete and user asks for the dashboard.

**What it does:** Creates the Analysis dashboard with text widgets, charts, and heatmap on top of an existing pipeline's Visualize gems.

**Which spec to read:** `domain-packs/strats-specifications/gold-strats-build-spec-v15-D.md`

**Pre-requisite:** Pipeline must exist and all Visualize gems must have data. If not, route to Pipeline Build first.

**Read:** `skills/strats/SKILL.md` then `gold-strats-build-spec-v15-D.md`.

---

### 4. CHECK / FIX PIPELINE → spec Section 6-7

**Triggers:** "check pipeline", "verify gems", "why is this chart empty", "pipeline check", "run the checklist", "fix pipeline", or when Visualize gems show 0 rows.

**What it does:** Runs the Visualize gem verification checklist from the pipeline spec.

**Check only:** Read `gold-strats-build-spec-v15-P.md` Section 6 (Task 6.3). Report gem row counts. Do NOT fix.
**Check + fix:** Same, but if 0 rows found, consult Section 7 (Troubleshooting). Max 2 fix attempts, then report and stop.

---

### 5. CHECK / FIX DASHBOARD → spec Section 8

**Triggers:** "check dashboard", "review dashboard", "run Section 8", "dashboard checklist", "fix dashboard", "sort is wrong", "chart is broken".

**What it does:** Runs Section 8 final review checklist (checks A through I) against the dashboard.

**Check only:** Read `gold-strats-build-spec-v15-D.md` Section 8. Report PASS/FAIL per check. Do NOT fix.
**Check + fix:** Same, but fix FAIL items. Max 3 fix attempts total, then report and stop.

---

### 6. UPDATE DASHBOARD TEXT → `strats-insights` skill

**Triggers:** "update chart titles", "add insights", "fix dashboard text", "update narrative", "investor story", "add key takeaways".

**What it does:** Updates text widgets and chart titles with data-driven numbers and investor framing.

**Read:** `skills/strats-insights/SKILL.md`

---

### 7. PROFILE DATA → `silver-profile` skill

**Triggers:** "profile the data", "data quality", "null analysis", "what does this pool look like", "outlier check", "field distribution".

**What it does:** Generates a data profile from the Silver CDM table — null rates, value distributions, outlier flags.

**Read:** `skills/silver-profile/SKILL.md`

---

### 8. VALIDATE AGAINST PROSPECTUS (v15) → `validation` skill

**Triggers:** "validate v15", "validate gold output", "benchmark comparison", "delta check".

**What it does:** Compares v15 Gold strats pipeline output against prospectus benchmark values. Reports PASS/FAIL with deltas. **For v15 spec only** — for OM/RA/Replines/YSOC validation, use route 14 (`strats-validation`).

**Read:** `skills/validation/SKILL.md`

---

### 9. INJECT DEAL METADATA → `deal-metadata-injection` skill

**Triggers:** "inject metadata", "set deal name", "deal_id is NULL", "post-harmonization", "fill deal fields", "which deal is this".

**What it does:** Populates deal_id, deal_name, asset_class, cutoff_date after harmonization.

**Read:** `skills/deal-metadata-injection/SKILL.md` + `domain-packs/deal-metadata-injection.md`

---

### 10. EXTRACT PROSPECTUS BUCKETS → `prospectus-bucket-extractor` skill

**Triggers:** "extract buckets from prospectus", "read the prospectus tables", "bucket config", "what are the strat ranges", "prospectus benchmarks".

**What it does:** Reads prospectus PDF, extracts bucket boundaries and benchmark values.

**Read:** `skills/prospectus-bucket-extractor/SKILL.md`

---

### 11. PIPELINE POST-MORTEM → `pipeline-postmortem` skill

**Triggers:** "post-mortem", "postmortem", "pipeline report", "diagnostic", "what happened", "debug the build", "capture build trace", "build report".

**What it does:** Generates a detailed diagnostic report of the most recent pipeline build. Captures compilation trace, execution results, verification sweep, spec compliance, retry budget, and skill environment. Writes a timestamped markdown file to `tests/` folder.

**When to use:** Run AFTER a pipeline build completes (success or failure). Useful for QA and engineering review.

**Read:** `skills/pipeline-postmortem/SKILL.md`

---

### 12. ASSET COMP → `asset-comp` skill

**Triggers:** "asset comp", "add to comp", "compare to other deals", "compare this tape", "cross-deal comparison", "extract comp", "insights on this deal", "what stands out", "write research note", "collateral analysis", "download prospectus", "refresh comp", "GMCAR comp", "show me past deals".

**What it does:** Five operations on the auto ABS asset comp table, any issuer:
1. **Extract** — compute comp metrics from a CDM tape (SQL) or prospectus (parse) — preview only
2. **Add** — extract + insert/merge into comp CSV (with merge confirmation)
3. **Compare** — side-by-side table against peers (read-only)
4. **Insight** — 3-5 AI-generated analytical observations (~10 sec)
5. **Research** — full collateral analysis PDF using `research-template.md` (~30 sec)

**Two input modes:** harmonized CDM tape (any issuer, most precise) or SEC prospectus (GMCAR/SDART/BMWOT/EART, adds Deal Size/Pricing Date).

**Pre-requisite for tape mode:** Tape must be cracked/harmonized to Auto-ABS CDM. If user has an original tape, route to harmonization first.

**Read:** `skills/asset-comp/SKILL.md`. For prospectus parsing: `domain-packs/asset-comp/prospectus-extraction-reference.md`. For research format: `domain-packs/asset-comp/research-template.md`.

---

### 13. COMBINE STRATS XLSX → `combine-strats-xlsx` skill

**Triggers:** "combine strats xlsx", "merge analysis exports", "combine the 4 tabs", "create combined workbook", "merge strats to single file", "create the combined export", "single xlsx with all tabs".

**What it does:** Takes individually exported Analysis xlsx files (OM Strats, RA Strats, Replines, YSOC Schedule) and combines them into a single multi-tab workbook matching the JPMC template format.

**Pre-requisite:** At least some of the 4 pipelines must have been exported as Analysis xlsx files in the `attachment/` folder.

**Read:** `skills/combine-strats-xlsx/SKILL.md`

---

### 14. STRATS VALIDATION → `strats-validation` skill

**Triggers:** "validate strats", "tie out", "check strats against prospectus", "verify strats output", "does this match the prospectus", "strats tie-out", "compare to prospectus table", "check this draft".

**What it does:** Two modes:
1. **Benchmark mode** — full validation of OM/RA pipeline output against pre-extracted prospectus CSV (30 sec)
2. **Tie-out mode** — user pastes a single prospectus table or draft, AI compares cell-by-cell (10 sec)

**Pre-requisite for benchmark mode:** `{deal_id}_prospectus_benchmark.csv` in domain-packs. For tie-out mode: no prerequisite, user just pastes a table.

**Read:** `skills/strats-validation/SKILL.md`

---

### 15. PROSPECTUS DRAFT TIE-OUT → `prospectus-tieout` skill

**Triggers:** "tie out this draft", "verify prospectus draft", "check this PDF against our tape", "prospectus QC", "collateral section review", "does the draft match our data", "read the draft and check the numbers".

**What it does:** Reads a prospectus draft (PDF/Word/pasted text), extracts all tables with numbers, queries the harmonized tape for each value, flags mismatches with error type classification (digit swap, transposition, off-by-one, swapped labels). Writes a tie-out report to Attachments.

**Also does:** Parameter tracing — "find where the YSOC threshold is defined" → searches PDF, finds all occurrences, verifies consistency with pipeline config.

**Read:** `skills/prospectus-tieout/SKILL.md`

---

## Disambiguation Rules

| User says... | Route to | NOT to |
|---|---|---|
| "show me the FICO distribution" | **adhoc-strats** (query existing data) | strats (build pipeline) |
| "build the FICO distribution" | **strats** (create pipeline model) | adhoc-strats |
| "compare this deal to past GMCAR deals" | **asset-comp** (compare, gmcar_history.csv) | adhoc-strats |
| "compare to other prime auto deals" | **asset-comp** (compare, cross_deal_comp.csv) | adhoc-strats |
| "cross-deal comp" | **asset-comp** (compare) | adhoc-strats |
| "compare FICO across vintages in this pool" | **adhoc-strats** (single-deal analysis) | asset-comp |
| "how does this GMCAR compare to prior" | **asset-comp** (compare, gmcar_history.csv) | adhoc-strats |
| user uploads prospectus + "compare" | **asset-comp** (prospectus mode) | adhoc-strats |
| user uploads prospectus + "extract buckets" | **prospectus-bucket-extractor** | asset-comp |
| "add this tape to the comp table" | **asset-comp** (add, tape mode) | adhoc-strats |
| "extract comp from this tape" | **asset-comp** (extract, tape mode) | adhoc-strats |
| "how does this tape compare to others" | **asset-comp** (extract → add → compare) | adhoc-strats |
| "what stands out about TAOT" | **asset-comp** (insight) | strats-insights |
| "insights on this deal vs peers" | **asset-comp** (insight) | strats-insights |
| "write a research note on TAOT" | **asset-comp** (research) | strats-insights |
| "collateral analysis for this deal" | **asset-comp** (research) | adhoc-strats |
| "show me past GMCAR deals" | **asset-comp** (compare, no extraction) | adhoc-strats |
| "download latest GMCAR prospectus" | **asset-comp** (prospectus mode) | strats |
| "the FICO chart is sorted wrong" | **check dashboard** (Section 8) | strats-insights |
| "update the FICO chart title" | **strats-insights** | check dashboard |
| "create a dashboard" | **build dashboard** (v15-D) | adhoc-strats |
| "create a dashboard from this query" | **adhoc-strats** (standalone analysis) | build dashboard |
| "run the pipeline" | Execute pipeline, NOT build it | strats (build) |
| "check the pipeline" | **check pipeline** (Section 6-7) | build pipeline |
| "what's wrong with my dashboard" | **check dashboard** (Section 8) | build dashboard |
| "combine the exports into one file" | **combine-strats-xlsx** | strats (build) |
| "merge all strats tabs" | **combine-strats-xlsx** | strats (build) |
| "export as single xlsx" | **combine-strats-xlsx** | adhoc-strats |
| "validate the strats output" | **strats-validation** (benchmark mode) | prospectus-tieout |
| "validate against v15 gold output" | **validation** (v15 spec) | strats-validation |
| "run full prospectus validation on OM/RA" | **strats-validation** (benchmark mode) | prospectus-tieout |
| "check this draft PDF against our data" | **prospectus-tieout** | strats-validation |
| "verify the prospectus draft" | **prospectus-tieout** | strats-validation |
| "tie out the collateral section" | **prospectus-tieout** | strats-validation |
| "find the YSOC threshold in the prospectus" | **prospectus-tieout** (parameter tracing) | adhoc-strats |
| "does this prospectus draft match our tape" | **prospectus-tieout** | asset-comp |

## When Multiple Skills Apply

If the request spans multiple routes (e.g., "build the pipeline and dashboard"):
1. Route to the FIRST skill (pipeline build)
2. Complete it fully (including stop-gate verification)
3. Report completion
4. THEN ask: "Pipeline is complete. Ready to build the dashboard?"
5. Never auto-chain — always pause between major phases

## When No Route Matches

If the request doesn't match any route above:
1. Check if it's a general SQL/data question → treat as adhoc-strats
2. Check if it's about the Prophecy platform → answer from your knowledge
3. If truly unclear → ask: "Are you looking to (a) query existing data, (b) build a new pipeline, (c) create a dashboard, or (d) something else?"
