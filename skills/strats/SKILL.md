---
name: strats
version: 1.0
description: >
  Use when the user wants to BUILD a new stratification pipeline and dashboard
  from scratch — creating Silver enrichment models, Gold distribution models,
  Visualize gems, and Analysis dashboards. Triggers include: "build strats",
  "build pipeline", "create strats pipeline", "reproduce prospectus tables",
  "set up distributions", or when no strats pipeline exists yet for a deal.
  Do NOT use this skill for ad-hoc queries on existing pipelines — use
  adhoc-strats instead. If the user says "show me",
  "what's the", "compare", "break down", "top 10", "which states", or asks
  analytical questions about a deal that already has a pipeline, route to
  adhoc-strats.
---

# Strats Transformation

Runtime Stage 2 skill. Builds Gold stratification tables and dashboards from Silver CDM.

<important_rule>Before executing, create a task plan: (1) Verify Silver CDM table exists and has rows — if not, tell user to harmonize first, (2) Verify deal_name and deal_id are NOT NULL — if they are, run deal-metadata-injection first, (3) Check if {deal_id}_bucket_config.md exists — if not, ask user if they want deal-specific or default buckets, (4) Read the pipeline spec (v15-P or v15-P-Template) and dashboard spec (v15-D), (5) Execute pipeline first, run stop-gate queries after each section, (6) Only after pipeline passes, execute dashboard spec, (7) Report: which stop-gates passed, final distribution count, any issues.</important_rule>

## Before you start

1. **Verify Silver tables exist.** If they don't, tell the user: "I need harmonized Silver data first. Would you like to harmonize a tape, or point me to existing Silver tables?"
2. **Verify deal metadata is populated.** Check that `deal_name`, `deal_id`, `asset_class` are not NULL. If they are, run the deal-metadata-injection skill first.

## Primary reference

Always execute pipeline and dashboard as separate specs, in sequence:

**Step 1 — Pipeline:** Choose one:
- `gold-strats-build-spec-v15-P.md` — for building a single-deal pipeline
- `gold-strats-build-spec-v15-P-Template.md` — for building a reusable template pipeline that works for any deal without code changes

**Step 2 — Dashboard:** After the pipeline passes all stop-gates:
- `gold-strats-build-spec-v15-D.md` — builds the Analysis dashboard on top of the pipeline's Visualize gems. Works with either pipeline spec.

### When to use which pipeline spec

| Scenario | Use |
|----------|-----|
| Building a pipeline for one specific deal | v15-P |
| Building a pipeline that will be reused across multiple deals | v15-P-Template |
| User says "template", "reusable", "any deal", "switch deals" | v15-P-Template |

## What the specs build

- **Pipeline 1:** Silver enrichment — reads CDM v20 table, adds bucket columns, state names, vehicle segments, powertrain classification via 3 seed CSV joins
- **Pipeline 2:** Gold strats analytics — distribution CTEs in a single UNION ALL, plus composition summary, geographic heatmap, and filter/sort models
- **Dashboard:** ~32 widgets (loan pool) or ~38 widgets (lease pool) — bar charts, pie charts, composition table, geographic heatmap, text widgets with data-driven insights

## CDM v20 column rules

Use CDM column names directly. Never use old patterns:
- `primary_value` not `balance`
- `original_fico` not `obligor_credit_score`
- `vehicle_make` not `vehicle_manufacturer_name`
- `orig_loan_interest_rate` not `original_interest_rate_percentage`
- See Build Spec Section 0 "CRITICAL: Do NOT Use These Patterns" table

## Reference data (3 seed CSVs)

Located in `domain-packs/reference-data/`:
- `state_reference.csv` — 57 rows, state codes to full names
- `vehicle_segment_reference.csv` — 205 models mapped to Car/CUV/SUV/Truck
- `powertrain_reference.csv` — 108 models mapped to BEV/PHEV/HEV (unmatched = ICE)

## Bucket configuration

Buckets are deal-specific, NOT universal:
- If `{deal_id}_bucket_config.md` exists → use deal-specific CASE statements
- If not → use `domain-packs/default-bucket-config.md` (validated against 7 deals)
- The Prospectus Bucket Extractor (v2.1) generates deal-specific configs from prospectus PDFs

## Universal distributions (always built)

Credit score, APR, original term, remaining term, LTV, geographic, geographic heatmap, model year, original amount financed, current principal balance, powertrain, vehicle segment, vehicle make, vehicle model

## Conditional distributions

- **Original mileage:** skip if >90% NULL
- **Lease-only (PTI, residual %, termination calendar, lease maturity):** only when `asset_class = 'auto_lease'`

## Prophecy-specific patterns

- Cross-pipeline reads MUST use `{{ source() }}` not `{{ ref() }}`
- Add all cross-pipeline tables to `prophecy-sources/sources.yml` first
- NEVER use CROSS JOIN — use window functions instead
- Models feeding Visualize gems use `"materialized": "ephemeral"`

## After building

Suggest validation: "Strats pipeline is built. Would you like me to validate the output against prospectus benchmarks?"
