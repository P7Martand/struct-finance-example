---
name: pipeline-postmortem
version: 1.0
description: >
  Generate a detailed diagnostic report after a pipeline build.
  Triggers: "post-mortem", "postmortem", "pipeline report", "diagnostic",
  "what happened", "debug the build", "capture build trace".
  Run this AFTER a pipeline build completes (success or failure).
  Creates a timestamped markdown report in the tests/ folder.
---

# Pipeline Post-Mortem Diagnostic

<important_rule>This skill produces a DIAGNOSTIC REPORT only. It does NOT modify any pipeline files, models, sources, or configurations. It reads and reports.</important_rule>

## When to use

Run this skill immediately after a pipeline build (success or failure) to capture a complete diagnostic trace. The report is written to `tests/` for QA and engineering review.

## Procedure

### Step 0: Pre-flight — verify output location

Check that the `tests/` folder exists at the project root. If not, create it.

### Step 1: Capture environment

Gather these facts by reading project files (do NOT guess — read the actual files):

| Data Point | How to Get It |
|---|---|
| Pipeline name | Read `pipelines/*.py` — the pipeline class name |
| Deal ID | From pipeline name or sources.yml entries |
| Spec version used | Read the spec file that was loaded — extract Version line |
| Spec file path | The actual file path that was read during the build |
| User's original prompt | The first user message that triggered the pipeline build |
| Skills loaded | List ALL skills that were read during this session (file paths) |
| Skills NOT loaded | List skills in `skills/*/SKILL.md` that exist on disk but were NOT read |
| Capabilities loaded | List capabilities in `capabilities/*.md` that were read |
| Domain packs loaded | List domain-pack files that were read |

### Step 2: Sources.yml audit

Read `prophecy-sources/sources.yml` and report:

| Table Name | Column Count | Source Type (Seed/Table) |
|---|---|---|
| (each source entry) | (count columns) | (check sourceType) |

Flag any entry with:
- 0 columns defined (missing schema)
- `sourceType = "Seed"` (spec violation)
- Empty source name `source('', ...)` (known bug)

### Step 3: Compilation trace

Report ALL `update_files` calls in this session:

| Attempt | Result | Error Count | Warning Count |
|---|---|---|---|
| 1 | SUCCESS/FAIL | N | N |
| 2 | ... | ... | ... |

For each FAILURE, list every error message verbatim. Categorize errors:

| Category | Count | Example |
|---|---|---|
| CTE name conflict | N | `cf_filtered conflicts with...` |
| Column cannot be resolved | N | `orig_ltv cannot be resolved` |
| Schema not defined | N | `schema not defined for table...` |
| Source name empty | N | `source('', ...)` |
| Other | N | (verbatim) |

### Step 4: Execution trace

Report ALL `execute_pipeline` calls:

| Attempt | Result | Error Message (if failed) |
|---|---|---|
| 1 | SUCCESS/FAIL | ... |

For a successful execution, report the interim row counts for EVERY process label:

| Process Label | Row Count |
|---|---|
| (each interim) | N |

Flag any `viz_*` gem with 0 rows.

### Step 5: Verification sweep trace

Report what verification was actually performed:

| Check | Ran? | Query Used | Result |
|---|---|---|---|
| Query 1: Silver row count + asset class | YES/NO | (exact SQL or "from execution response") | PASS/FAIL + values |
| Query 2: Distribution completeness | YES/NO | (exact SQL) | PASS/FAIL + values |
| Check 3: Gem data | YES/NO | (from execution response) | PASS/FAIL |
| Stale table check (DESCRIBE) | YES/NO | | |

### Step 6: Spec compliance checklist

Check these by reading the actual generated files:

| Rule | Compliant? | Evidence |
|---|---|---|
| CTE names use model prefixes | YES/NO | List any generic names found (filtered, bucketed, sorted) |
| No seeds used | YES/NO | Check for `/seeds/*.csv` files and `sourceType = "Seed"` |
| No ref() used | YES/NO | `grep -r "ref(" models/` |
| source() used everywhere | YES/NO | `grep -r "source(" models/` |
| primary_value used (not securitization_value) | YES/NO | `grep -r "securitization_value" models/` |
| asset_class not hardcoded | YES/NO | `grep -r "'auto_loan'\|'auto_lease'" models/` |
| Materialization: silver_enriched = table | YES/NO | Check schema.yml |
| Materialization: all_distributions = table | YES/NO | Check schema.yml |
| Materialization: chart_final models = ephemeral | YES/NO | Check schema.yml |
| input_ports declared on chart_final models | YES/NO | Check pipeline.py |

### Step 7: Retry budget and timeline

<important_rule>Section 7 is MANDATORY for ALL builds, regardless of success/failure or retry count. Even a perfect first-run build needs phase timing and resource usage documented. "No retries" does NOT mean "nothing to report" — timing and resource data are ALWAYS captured.</important_rule>

#### 7a. Phase-by-phase timing (ALWAYS REQUIRED)

Reconstruct the timeline from conversation memory, tool call sequence, and file creation timestamps. For each phase below, estimate duration and document status.

**CAPTURE THESE PHASES EVEN ON FIRST-RUN SUCCESS:**

| Phase | How to Estimate | Status Options |
|-------|-----------------|----------------|
| Pre-flight (CDM check, asset class) | First SQL query to pre-flight complete | PASS/FAIL/SKIP |
| Spec + domain pack loading | File reads of spec, bucket config, knowledge base | — |
| Silver enrichment model | Model file write start to completion | PASS/FAIL |
| All distributions model | Model file write start to completion | PASS/FAIL |
| Composition + heatmap | Model file writes | PASS/FAIL |
| Chart final models | All chart_*_final.sql files written | PASS/FAIL |
| sources.yml generation | DESCRIBE queries + file write | PASS/SKIP |
| Compile (update_files) | Tool call duration | PASS/FAIL |
| Execute (execute_pipeline) | Tool call duration | PASS/FAIL |
| Verification sweep | SQL queries after execution | PASS/FAIL |
| **Total** | **Sum of above** | |

If exact timing is unavailable, use these estimation heuristics:
- **<1m** for simple phases (file reads, single SQL query)
- **1-3m** for model generation (complex SQL file writes with many CTEs)
- **2-5m** for compile/execute cycles
- **30s-1m** for verification sweep (2-3 SQL queries)

#### 7b. Bottleneck identification (ALWAYS REQUIRED)

Even on a perfect first-run success, identify the TOP 3 phases by duration and explain why. This data is essential for optimizing future builds.

| Rank | Phase | Duration | Why it took this long |
|---|---|---|---|
| 1 | ... | Xs | ... |
| 2 | ... | Xs | ... |
| 3 | ... | Xs | ... |

#### 7c. Retry details (ONLY IF RETRIES OCCURRED)

If retries = 0, state: "No retries occurred. Build completed on first attempt." Then move to 7d.

If retries > 0, document:

| Metric | Value |
|---|---|
| Total retries used | X of 5 |
| Total compile attempts | N |
| Total execution attempts | N |

| Retry # | Trigger (what failed) | Fix applied | Outcome |
|---|---|---|---|
| 1 | ... | ... | ... |

#### 7d. Resource usage (ALWAYS REQUIRED)

Token metrics are not directly accessible. Always capture these proxy indicators:

| Signal | Value | How to Determine |
|---|---|---|
| Context compacted during build? | YES/NO | System message mentions "compacted from previous" |
| Compaction trigger | (phase, if known) | Which phase was the most token-expensive |
| Files created | N | Count of Write tool calls that created new files |
| Files read (skills/specs/configs) | N | Count of Read tool calls on skills, specs, domain packs |
| SQL queries executed | N | Count of all sql_query_tool and DESCRIBE calls |
| Tool calls (estimated total) | N | Sum of all tool invocations |

### Step 8: Write the report

<important_rule>Write the complete report as a markdown file to `tests/pipeline-postmortem-{YYYYMMDD}-{HHMMSS}.md`. Use the current timestamp. After writing, verify the file exists by reading it back. Then tell the user to sync and track the tests/ folder so the report is preserved.</important_rule>

The report filename format: `pipeline-postmortem-20260416-143022.md`

After writing, tell the user:

```
Post-mortem report written to tests/pipeline-postmortem-{timestamp}.md
Please sync the project to ensure this file is tracked and preserved.
Verify the file appears in the project's tests/ folder.
```

## Report template

The output file should follow this structure:

```markdown
# Pipeline Post-Mortem: {pipeline_name}

**Date:** {timestamp}
**Deal:** {deal_id}
**Spec:** {spec_version} ({spec_file_path})
**User Prompt:** "{original prompt that triggered the build}"
**Overall Result:** SUCCESS / FAILED at {phase}
**Total Time:** ~{X}m
**Retries Used:** {N} of 5

## Skills Environment
(Step 1 output)

## Sources.yml Audit
(Step 2 output)

## Compilation Trace
(Step 3 output)

## Execution Trace
(Step 4 output)

## Verification Sweep
(Step 5 output)

## Spec Compliance
(Step 6 output)

## Retry Budget & Timeline

### Phase-by-Phase Timing
(Step 7a output — table with every phase, duration, status)

### Bottlenecks
(Step 7b output — top 3 phases by duration with explanation)

### Retries
(Step 7c output)

### Resource Usage
(Step 7d output — compaction, file counts, query counts)

## Recommendations
- (any issues found that should be fixed in the spec or skills)
```
