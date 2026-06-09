---
name: combine-strats-xlsx
version: 1.0
description: >
  Combines individually exported Analysis xlsx files (OM Strats, RA Strats,
  Replines, YSOC Schedule) into a single multi-tab workbook matching the
  JPMC template format. Run after all 4 pipelines have been exported.
---

# Combine Strats XLSX

Combines multiple Analysis export xlsx files into a single workbook with formatted sheets.

## Triggers

- "combine strats xlsx"
- "merge analysis exports"
- "combine analysis xlsx"
- "merge strats to single file"
- "create combined strats workbook"
- "combine the 4 tabs"
- "create the combined export"

## Input

Analysis export files matching these filename patterns (can be in any folder):

| Filename Pattern | Sheet Name |
|---|---|
| `analysis_om_strats_analysis_*.xlsx` | `OM Strats` |
| `analysis_ra_strats_analysis_*.xlsx` | `RA Strats` |
| `analysis_replines_analysis_*.xlsx` | `Replines` |
| `analysis_ysoc_schedule_analysis_*.xlsx` | `YSOC Schedule` |

Each source file has a single sheet named `Analysis` which gets renamed in the combined workbook.

<important_rule>
The files may NOT be in `attachment/`. Before running, determine where the exported xlsx files are located. Check: the current working directory, `attachment/`, any folder the user mentions, or ask the user. Pass the correct folder path as `input_dir` below.
</important_rule>

## Output

Single combined workbook: `combined_strats.xlsx` (saved to same folder as inputs, or wherever the user specifies)

Sheets in this order (matching JPMC template):
1. `OM Strats` — Offering Memorandum stratifications (11 tables)
2. `RA Strats` — Rating Agency stratifications (18 tables)
3. `Replines` — APR × Remaining Term cross-tab
4. `YSOC Schedule` — Yield supplement overcollateralization schedule

## Execution

```python
from openpyxl import load_workbook, Workbook
from copy import copy
import glob
import os

# Set this to wherever the exported Analysis xlsx files are
input_dir = "."  # <-- ADJUST to actual folder containing the exports

# Sheet order and filename patterns — names must match JPMC template exactly
sheet_configs = [
    ("OM Strats", "analysis_om_strats_analysis_*.xlsx"),
    ("RA Strats", "analysis_ra_strats_analysis_*.xlsx"),
    ("Replines", "analysis_replines_analysis_*.xlsx"),
    ("YSOC Schedule", "analysis_ysoc_schedule_analysis_*.xlsx"),
]

# Create new workbook (remove default empty sheet)
output_wb = Workbook()
output_wb.remove(output_wb.active)

for sheet_name, file_pattern in sheet_configs:
    # Find matching file in input_dir
    matches = glob.glob(os.path.join(input_dir, file_pattern))
    if not matches:
        print(f"WARNING: No file found for {file_pattern} in {input_dir}")
        continue

    # If multiple matches, take the most recent (highest timestamp)
    file_path = sorted(matches)[-1]
    print(f"Processing {sheet_name} from {file_path}...")

    # Load source workbook
    src_wb = load_workbook(file_path)
    src_ws = src_wb.active

    # Create destination sheet with template-matching name
    dst_ws = output_wb.create_sheet(title=sheet_name)

    # Copy cell values and styles
    for row in src_ws.iter_rows():
        for cell in row:
            new_cell = dst_ws.cell(row=cell.row, column=cell.column, value=cell.value)

            if cell.has_style:
                new_cell.font = copy(cell.font)
                new_cell.border = copy(cell.border)
                new_cell.fill = copy(cell.fill)
                new_cell.number_format = copy(cell.number_format)
                new_cell.protection = copy(cell.protection)
                new_cell.alignment = copy(cell.alignment)

    # Copy column widths
    for col_letter, col_dim in src_ws.column_dimensions.items():
        dst_ws.column_dimensions[col_letter].width = col_dim.width

    # Copy row heights
    for row_num, row_dim in src_ws.row_dimensions.items():
        dst_ws.row_dimensions[row_num].height = row_dim.height

    # Copy merged cells
    for merged_range in src_ws.merged_cells.ranges:
        dst_ws.merge_cells(str(merged_range))

    print(f"  Copied {src_ws.max_row} rows x {src_ws.max_column} cols")

# Save to same folder as inputs
output_path = os.path.join(input_dir, "combined_strats.xlsx")
output_wb.save(output_path)
print(f"\nSaved to: {output_path}")
print(f"Sheets: {output_wb.sheetnames}")

# Validate row counts
for sheet_name in output_wb.sheetnames:
    ws = output_wb[sheet_name]
    print(f"  {sheet_name}: {ws.max_row} rows x {ws.max_column} cols")
```

<important_rule>
After saving the file:
1. Call `update_files` immediately to sync to Prophecy's workspace
2. Verify the file exists by reading it back
3. If the file was deleted, re-create and call `update_files` again

Without `update_files`, the file exists only in the execution environment and the user cannot see it.
</important_rule>

<important_rule>
Validate row counts after combining. Expected minimums:
- OM Strats: ~50-60 rows (summary + 11 distributions)
- RA Strats: ~80-100 rows (summary + 18 distributions)
- Replines: ~20-30 rows (below-threshold + above-threshold + grand total)
- YSOC Schedule: exactly 102 rows (101 periods + 1 totals)

If any sheet has fewer than 10 rows, the Analysis export is likely incomplete.
Re-export the Analysis for that pipeline before combining.
</important_rule>

## What Gets Preserved

- Cell values
- Font styles (bold, italic, size, color)
- Cell borders
- Fill colors and patterns
- Number formats (currency, percentages, decimals)
- Cell alignment
- Column widths
- Row heights
- Merged cells (titles, section headers)

## Notes

- Each source file has a single sheet named `Analysis` — this gets renamed to the template-standard name
- Glob patterns handle timestamped filenames from Prophecy Analysis exports
- If multiple files match a pattern, the latest (highest timestamp in filename) is used
- Not all 4 files are required — the skill produces whatever tabs are available and warns about missing ones
- Output file is overwritten if it exists
- The agent MUST set `input_dir` to the correct folder before running — check where the user's exports landed
