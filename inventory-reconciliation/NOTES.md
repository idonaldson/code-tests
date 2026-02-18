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

#### Architecture:

I chose flat modules with pure functions (`loader.py`, `differ.py`, `report.py`, `normalize.py`, `schema.py`) over
two alternatives I considered:

1. Pipeline pattern. loader → normalizer → diff check → reporter as chained steps. This is appealing for
   composability, but this tool has a fixed three step workflow. A pipeline approach would add abstraction without
   any flexibility. Without more requirements, I don't see a realistic scenario where someone would reorder the steps. 
   The flat structure makes the call chain obvious from `reconcile.py`.

2. Class hierarchy. This would centralize state in the tool but would create coupling. 
   The current design also lets us test everything independently.

#### Data Modeling

1. dataclasses over NamedTuples9. NamedTuples were considered, but dataclasses give us explicit field names 
`Change(change_type=..., snap1=..., snap2=...)` vs positional args. I think it reads easier and the performance hit here
is close to nonexistent given the scale of the data.

2. Schema detection from the CSV header row. The two snapshots use different column and rather than hardcoding a mapping or
requiring a config, `schema.py` detects the schema from headers. This means the tool handles either format
without the user specifying which is which. If the schema were to change again, I would revisit this decision and add
a config option. But I'm trying to avoid overengineering this take-home.

#### Trade-offs

1. Normalize at load time.`differ.py` only sees clean data. The alternative would be to normalize
   during comparison and would mean the difference module would need to know about SKU formats and date parsing. This 
   violates the separation of concerns I was going for. The trade-off is that normalization issues happen in the loader phase, not the
   comparison phase.

2. Duplicates. we never silently discard rows. The differ script uses the first occurrence. This was a deliberate choice: 
   in a production setting we would never discard data without explicit rules in place and logs of it happening. Failing on
   duplicates is not realistic when dealing with real world data that I don't have control over. If we knew duplicates 
   should never happen, perhaps failing is right, but I don't, so flagging is right and lets a human decide.

3. Negatives. Again, I'm leaving resolution to a human. Without domain context on
   what negatives represent, I feel like rejecting them would be a problem.

4. CSV streaming. The dataset supplied for this test is very small, but using csv streaming from the
   standard library has zero dependencies, handles larger test files, and keeps the deployment footprint
   minimal if this was to be dropped in AWS Lambda, for example. Pandas would add ~150MB to the runtime for functionality 
   we don't need. I constantly dealt with size issues in production code with pandas/numby trying to sneak in.

#### Process

I used Claude Code as a pair programmer: one terminal running Claude, another running tests. I directed the
architecture and data modeling decisions above, had Claude build the happy path first, then iterated on edge
cases. My role was steering the design and catching issues during development rather than reviewing after the fact.

### How to Run

Requires [uv](https://docs.astral.sh/uv/getting-started/installation/) (manages Python version and dependencies).

```bash
# Install dependencies
uv sync

# Run reconciliation
uv run python reconcile.py data/snapshot_1.csv data/snapshot_2.csv --output-dir output

or with detailed output 

uv run python reconcile.py data/snapshot_1.csv data/snapshot_2.csv --include-summary-details --output-dir output


# Run tests
uv run pytest tests/ -v
```

Output files are written to `output/`:
- `reconciliation.csv` — one row per SKU with change type and quantities
- `data_quality_issues.csv` — all flagged data quality issues
- `summary.json` — aggregate counts
