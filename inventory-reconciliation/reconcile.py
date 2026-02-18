from __future__ import annotations

import argparse
import sys
import os

from loader import load_inventory
from differ import reconcile
from report import (
    write_changes_csv,
    write_issues_csv,
    write_summary_json,
    print_summary,
)


def _validate_inputs(snap1: str, snap2: str) -> None:
    for label, path in [("snap1", snap1), ("snap2", snap2)]:
        if not os.path.isfile(path):
            sys.exit(f"Error: {label} file not found: {path}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Reconcile two inventory snapshots")
    parser.add_argument("snap1", help="Path to first (older) snapshot CSV")
    parser.add_argument("snap2", help="Path to second (newer) snapshot CSV")
    parser.add_argument(
        "--output-dir", default="output", help="Directory for output files"
    )
    parser.add_argument(
        "--include-summary-details",
        action="store_true",
        help="Include per-SKU changes and issues in summary.json",
    )
    args = parser.parse_args()

    _validate_inputs(args.snap1, args.snap2)

    try:
        snap1_index, snap1_issues = load_inventory(args.snap1, "snap1")
        snap2_index, snap2_issues = load_inventory(args.snap2, "snap2")
    except ValueError as e:
        sys.exit(f"Error: failed to load CSV: {e}")

    result = reconcile(snap1_index, snap2_index, snap1_issues, snap2_issues)

    output_dir = args.output_dir
    try:
        write_changes_csv(result, os.path.join(output_dir, "reconciliation.csv"))
        write_issues_csv(
            result.issues, os.path.join(output_dir, "data_quality_issues.csv")
        )
        write_summary_json(
            result,
            os.path.join(output_dir, "summary.json"),
            detailed=args.include_summary_details,
        )
    except OSError as e:
        sys.exit(f"Error: failed to write output: {e}")

    print_summary(result)


if __name__ == "__main__":
    main()
