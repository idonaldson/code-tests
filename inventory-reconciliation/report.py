from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter

from models import ReconciliationResult, ChangeType, DataQualityIssue, Change


def write_changes_csv(result: ReconciliationResult, path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "sku",
                "name",
                "change_type",
                "snap1_quantity",
                "snap2_quantity",
                "quantity_delta",
                "snap1_location",
                "snap2_location",
                "snap1_date",
                "snap2_date",
            ]
        )
        for change in result.changes:
            if change.change_type == ChangeType.REMOVED:
                writer.writerow(
                    [
                        change.snap1.sku,
                        change.snap1.name,
                        change.change_type.value,
                        change.snap1.quantity,
                        "",
                        "",
                        change.snap1.location,
                        "",
                        change.snap1.counted_date,
                        "",
                    ]
                )
            elif change.change_type == ChangeType.ADDED:
                writer.writerow(
                    [
                        change.snap2.sku,
                        change.snap2.name,
                        change.change_type.value,
                        "",
                        change.snap2.quantity,
                        "",
                        "",
                        change.snap2.location,
                        "",
                        change.snap2.counted_date,
                    ]
                )
            else:
                qty_changed = change.change_type in (
                    ChangeType.QUANTITY_CHANGED,
                    ChangeType.CHANGED,
                )
                delta = change.snap2.quantity - change.snap1.quantity if qty_changed else ""
                writer.writerow(
                    [
                        change.snap1.sku,
                        change.snap1.name,
                        change.change_type.value,
                        change.snap1.quantity,
                        change.snap2.quantity,
                        delta,
                        change.snap1.location,
                        change.snap2.location,
                        change.snap1.counted_date,
                        change.snap2.counted_date,
                    ]
                )


def write_issues_csv(issues: list[DataQualityIssue], path: str) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(
            ["source", "line_number", "field", "issue", "raw_value", "resolved_value"]
        )
        for issue in issues:
            writer.writerow(
                [
                    issue.source,
                    issue.line_number,
                    issue.field,
                    issue.issue,
                    issue.raw_value,
                    issue.resolved_value,
                ]
            )


def build_summary(result: ReconciliationResult) -> dict:
    counts = Counter(c.change_type.value for c in result.changes)
    return {
        "total_skus": len(result.changes),
        "matched": counts.get("matched", 0),
        "quantity_changed": counts.get("quantity_changed", 0),
        "location_changed": counts.get("location_changed", 0),
        "changed": counts.get("changed", 0),
        "added": counts.get("added", 0),
        "removed": counts.get("removed", 0),
        "data_quality_issues": len(result.issues),
    }


def _change_to_dict(change: Change) -> dict:
    rec = change.snap1 or change.snap2
    entry = {
        "sku": rec.sku,
        "name": rec.name,
        "change_type": change.change_type.value,
    }
    if change.change_type == ChangeType.REMOVED:
        entry["snap1_quantity"] = change.snap1.quantity
        entry["snap1_location"] = change.snap1.location
        entry["snap1_date"] = change.snap1.counted_date
    elif change.change_type == ChangeType.ADDED:
        entry["snap2_quantity"] = change.snap2.quantity
        entry["snap2_location"] = change.snap2.location
        entry["snap2_date"] = change.snap2.counted_date
    else:
        entry["snap1_quantity"] = change.snap1.quantity
        entry["snap2_quantity"] = change.snap2.quantity
        if change.change_type in (ChangeType.QUANTITY_CHANGED, ChangeType.CHANGED):
            entry["delta"] = change.snap2.quantity - change.snap1.quantity
        entry["snap1_location"] = change.snap1.location
        entry["snap2_location"] = change.snap2.location
        entry["snap1_date"] = change.snap1.counted_date
        entry["snap2_date"] = change.snap2.counted_date
    return entry


def _issue_to_dict(issue: DataQualityIssue) -> dict:
    return {
        "source": issue.source,
        "line_number": issue.line_number,
        "field": issue.field,
        "issue": issue.issue,
        "raw_value": issue.raw_value,
        "resolved_value": issue.resolved_value,
    }


def build_detailed_summary(result: ReconciliationResult) -> dict:
    summary = build_summary(result)
    summary["details"] = {
        "changes": [
            _change_to_dict(c) for c in result.changes
        ],
        "issues": [_issue_to_dict(i) for i in result.issues],
    }
    return summary


def write_summary_json(
    result: ReconciliationResult, path: str, *, detailed: bool = False
) -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    summary = build_detailed_summary(result) if detailed else build_summary(result)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
        f.write("\n")


def print_summary(result: ReconciliationResult, file=sys.stdout) -> None:
    summary = build_summary(result)
    print("\n=== Reconciliation Summary ===", file=file)
    print(f"Total unique SKUs:     {summary['total_skus']}", file=file)
    print(f"Matched (no change):   {summary['matched']}", file=file)
    print(f"Quantity changed:      {summary['quantity_changed']}", file=file)
    print(f"Location changed:      {summary['location_changed']}", file=file)
    print(f"Changed (qty + loc):   {summary['changed']}", file=file)
    print(f"Added (new in snap2):  {summary['added']}", file=file)
    print(f"Removed (snap1 only):  {summary['removed']}", file=file)
    print(f"Data quality issues:   {summary['data_quality_issues']}", file=file)
    print("==============================\n", file=file)
