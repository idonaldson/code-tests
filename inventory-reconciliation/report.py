from __future__ import annotations

import csv
import json
import os
import sys
from collections import Counter

from models import ReconciliationResult, ChangeType, DataQualityIssue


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
                "location",
                "snap1_date",
                "snap2_date",
            ]
        )
        for change_type, rec1, rec2 in result.changes:
            if change_type == ChangeType.REMOVED:
                writer.writerow(
                    [
                        rec1.sku,
                        rec1.name,
                        change_type.value,
                        rec1.quantity,
                        "",
                        "",
                        rec1.location,
                        rec1.counted_date,
                        "",
                    ]
                )
            elif change_type == ChangeType.ADDED:
                writer.writerow(
                    [
                        rec1.sku,
                        rec1.name,
                        change_type.value,
                        "",
                        rec1.quantity,
                        "",
                        rec1.location,
                        "",
                        rec1.counted_date,
                    ]
                )
            else:
                delta = rec2.quantity - rec1.quantity
                writer.writerow(
                    [
                        rec1.sku,
                        rec1.name,
                        change_type.value,
                        rec1.quantity,
                        rec2.quantity,
                        delta,
                        rec1.location,
                        rec1.counted_date,
                        rec2.counted_date,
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
    counts = Counter(ct.value for ct, _, _ in result.changes)
    return {
        "total_skus": len(result.changes),
        "matched": counts.get("matched", 0),
        "quantity_changed": counts.get("quantity_changed", 0),
        "added": counts.get("added", 0),
        "removed": counts.get("removed", 0),
        "data_quality_issues": len(result.issues),
    }


def _change_to_dict(change_type: ChangeType, rec1, rec2) -> dict:
    entry = {
        "sku": rec1.sku,
        "name": rec1.name,
        "change_type": change_type.value,
        "location": rec1.location,
    }
    if change_type == ChangeType.REMOVED:
        entry["snap1_quantity"] = rec1.quantity
        entry["snap1_date"] = rec1.counted_date
    elif change_type == ChangeType.ADDED:
        entry["snap2_quantity"] = rec1.quantity
        entry["snap2_date"] = rec1.counted_date
    else:
        entry["snap1_quantity"] = rec1.quantity
        entry["snap2_quantity"] = rec2.quantity
        entry["delta"] = rec2.quantity - rec1.quantity
        entry["snap1_date"] = rec1.counted_date
        entry["snap2_date"] = rec2.counted_date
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
            _change_to_dict(ct, rec1, rec2) for ct, rec1, rec2 in result.changes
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
    print(f"Added (new in snap2):  {summary['added']}", file=file)
    print(f"Removed (snap1 only):  {summary['removed']}", file=file)
    print(f"Data quality issues:   {summary['data_quality_issues']}", file=file)
    print("==============================\n", file=file)
