# Inventory Reconciliation Notes
## 2026-02-18
### Assumptions
1. We can't ask for clarification on the inventory table names.

2. `snapshot_2.csv` is a more recent export with updated column names. I'm going to assume
   that the previous snapshot is from an older version of the data model and the inventory table names have been
   updated.

3. The example data is a small sample set, 70-80 items in each export csv. This could easily be done with Pandas for
   this specific use case, but if there are larger test datasets this becomes a bottleneck. A better approach would be
   to use a database like SQLite, Postgres, or MySQL. However, that's way overengineered for this use case. I'm going to
   use csv streaming, which is part of the standard library and can handle larger test datasets if they exist, and we
   want to test it. Using pure csv streaming also allows us to deploy this somewhere like AWS Lambda without having concerns
   about the size of the runtime environment.

4. We only want to compare 2 snapshots at a time. 

### Data Issues
Data issues were immediately found by manually looking at the two csv files.
- Column names are different between the two csv files.
- SKU formatting inconsistencies: missing hyphens (`SKU005`, `SKU018`), lowercase (`sku-008`)
- Whitespace in names (5 occurrences across both snapshots)
- Float quantities (`70.0`, `80.00`) instead of integers
- Negative quantity (`-5`) on a duplicate SKU-045 row
- Duplicate SKU: SKU-045 appears twice in snap2
- Date format inconsistency: `01/15/2024` instead of ISO `2024-01-15`
- Name mismatch: `Multimeter Pro` vs `Multimeter Professional` for SKU-045

14 issues total detected and flagged by the tool.

### Approach

My first step was to use plan mode with Claude Code Opus 4.6 and an iterative planning session until the generated plan
aligned with what I wanted the tooling to produce. With this small of a task I didn't see a need to use a skill agent,
or any extra bits on top of claude code, this assignment should be straightforward Python and Claude Code can easily handle it.

Claude built the happy path first. Then we iterate. Add handling for Windows UTF-8 BOM, edge cases such as missing
fields, or empty rows.

When I'm building with Claude Code, I like to have one terminal open for Claude Code and one running tests. I find it
much easier to catch any bugs or issues in the code before Claude thinks it's done, then I can interupt the tooling and 
redirect Claude as it's working. It's like pair programming in a sense.

~20 minutes of coding with Claude, it thinks it's done. Now we do a review and pick apart anything that looks hacky and rework the parts that need it.

Architecture is flat modules with pure functions and dataclasses — no class hierarchies. Each normalizer returns a
`(cleaned_value, list[str])` tuple so issue collection is side-effect free. Schema detection auto-maps column names
from the CSV header row, so the tool works with either snapshot format without hardcoding.

Key decisions:
- Normalize at load time — `differ.py` only sees clean data
- Duplicates: keep all, flag, pick first — we will never silently discard rows
- Negatives: flag, don't reject — leaves resolution to a human reviewer. If I had the ability to ask follow up clarification questions,
   we perhaps may be able to automate this, but without knowing more, I'll just flag them for review.
- Three output files: `reconciliation.csv`, `data_quality_issues.csv`, `summary.json`

### How to Run

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) (manages Python version and dependencies).

```bash
# Install dependencies
uv sync

# Run reconciliation
uv run python reconcile.py data/snapshot_1.csv data/snapshot_2.csv --output-dir output

# Run tests
uv run pytest tests/ -v
```

Output files are written to `output/`:
- `reconciliation.csv` — one row per SKU with change type and quantities
- `data_quality_issues.csv` — all flagged data quality issues
- `summary.json` — aggregate counts
