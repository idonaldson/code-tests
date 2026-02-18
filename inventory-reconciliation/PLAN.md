# Inventory Reconciliation - Implementation Plan

## Context

Build a Python tool that compares two weekly inventory CSV snapshots and produces a reconciliation report identifying what changed, what was added/removed, and any data quality issues. The two snapshots have **different column names** and contain ~14 intentional data quality issues (malformed SKUs, whitespace, float quantities, negative values, duplicates, date format inconsistencies, name mismatches).

Requirements: production-ready code, full test coverage, stdlib `csv` streaming (no pandas).

## Architecture

Flat module structure — functions + dataclasses, no class hierarchies. Each module is independently testable.

```
inventory-reconciliation/
├── models.py          # dataclasses: InventoryRecord, DataQualityIssue, ReconciliationResult
├── normalize.py       # pure functions: normalize_sku, parse_quantity, normalize_date, clean_name
├── schema.py          # ColumnMapping dataclass + detect_schema from headers
├── loader.py          # csv.DictReader streaming generator + load_inventory index builder
├── differ.py          # reconcile() — match/diff/add/remove logic
├── report.py          # write_changes_csv, write_issues_csv, write_summary_json, print_summary
├── reconcile.py       # argparse CLI entry point
├── tests/
│   ├── test_normalize.py
│   ├── test_schema.py
│   ├── test_loader.py
│   ├── test_differ.py
│   ├── test_report.py
│   ├── test_integration.py
│   └── fixtures/          # small CSVs for unit tests
├── output/                # generated at runtime
├── NOTES.md
└── data/                  # existing, untouched
```

## Data Quality Issues to Handle

| # | Issue | Location | Handling |
|---|-------|----------|----------|
| 1 | SKU missing hyphen (`SKU005`, `SKU018`) | snap2 lines 6, 19 | Regex: `SKU(\d)` → `SKU-\1` |
| 2 | SKU lowercase (`sku-008`) | snap2 line 9 | `.upper()` |
| 3 | Whitespace in names (5 occurrences) | both snapshots | `.strip()` |
| 4 | Float quantities (`70.0`, `80.00`) | snap2 lines 3, 8 | Parse float, assert `.is_integer()`, cast to int |
| 5 | Negative quantity (`-5`) | snap2 line 54 | Flag, keep value as-is |
| 6 | Duplicate SKU (SKU-045 × 2) | snap2 lines 44, 54 | Keep both, flag, use first by line_number for comparison |
| 7 | Date format (`01/15/2024`) | snap2 line 34 | Try ISO first, fallback MM/DD/YYYY |
| 8 | Name mismatch (`Multimeter Pro` vs `Professional`) | snap1/snap2 | Flag as issue, still match on SKU |
| 9 | Different column names between files | headers | Schema detection from header row |

## Key Design Decisions

1. **Normalize at load time** — differ operates on clean data only
2. **Every normalizer returns `(cleaned_value, list[str])` tuples** — pure, no side effects
3. **Duplicates: keep all, flag, pick first** — never silently discard
4. **Negatives: flag, don't reject** — leave resolution to humans
5. **Schema auto-detection from headers** — no hardcoded file assumptions
6. **Three output files**: `reconciliation.csv` (main report), `data_quality_issues.csv`, `summary.json`

## Expected Results

| Category | Count |
|----------|-------|
| Matched (no qty change) | ~5 |
| Quantity changed | ~68 |
| Removed (snap1 only) | 2 (SKU-025, SKU-026) |
| Added (snap2 only) | 5 (SKU-076–080) |
| Data quality issues | ~14 |

## Implementation Order

Each step gets its own commit:

1. **`models.py`** — InventoryRecord (frozen dataclass with sku, raw_sku, name, quantity, location, counted_date, source, line_number), DataQualityIssue, ReconciliationResult, ChangeType enum
2. **`normalize.py` + `tests/test_normalize.py`** — all 4 normalizers with full edge case coverage
3. **`schema.py` + `tests/test_schema.py`** — ColumnMapping + header detection
4. **`loader.py` + `tests/test_loader.py`** — streaming generator + index builder, test fixtures in `tests/fixtures/`
5. **`differ.py` + `tests/test_differ.py`** — reconciliation algorithm, duplicate resolution, name mismatch detection
6. **`report.py` + `tests/test_report.py`** — CSV/JSON writers, stdout summary
7. **`reconcile.py`** — CLI wiring with argparse
8. **`tests/test_integration.py`** — end-to-end against real data, assert exact counts
9. **`NOTES.md`** — expand existing notes with data quality findings and approach summary
10. **Run full pipeline** and commit `output/` results

## Verification

1. `python -m pytest tests/ -v` — all tests pass
2. `python reconcile.py data/snapshot_1.csv data/snapshot_2.csv --output-dir output` — runs clean, produces 3 output files
3. Inspect `output/reconciliation.csv` — one row per unique SKU across both snapshots
4. Inspect `output/data_quality_issues.csv` — ~14 issues with correct source/line/field
5. Inspect `output/summary.json` — aggregate counts match expectations
