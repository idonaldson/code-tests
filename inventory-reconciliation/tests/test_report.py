import sys
import os
import json
import csv
import tempfile
from io import StringIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import InventoryRecord, DataQualityIssue, ReconciliationResult, ChangeType, Change
from report import (
    write_changes_csv,
    write_issues_csv,
    write_summary_json,
    print_summary,
    build_summary,
    build_detailed_summary,
)


def _rec(sku, name="Test", quantity=10, source="snap1", line=2):
    return InventoryRecord(sku, sku, name, quantity, "WH-A", "2024-01-08", source, line)


def _make_result():
    result = ReconciliationResult()
    result.changes = [
        Change(
            ChangeType.MATCHED,
            _rec("SKU-001", quantity=100),
            _rec("SKU-001", quantity=100, source="snap2"),
        ),
        Change(
            ChangeType.QUANTITY_CHANGED,
            _rec("SKU-002", quantity=50),
            _rec("SKU-002", quantity=40, source="snap2"),
        ),
        Change(ChangeType.REMOVED, _rec("SKU-003"), None),
        Change(ChangeType.ADDED, None, _rec("SKU-004", source="snap2")),
    ]
    result.issues = [
        DataQualityIssue("snap2", 3, "sku", "test issue", "raw", "clean"),
    ]
    return result


class TestWriteChangesCsv:
    def test_writes_correct_rows(self):
        result = _make_result()
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, dir=tempfile.gettempdir()
        ) as f:
            path = f.name
        try:
            write_changes_csv(result, path)
            with open(path, newline="") as f:
                rows = list(csv.reader(f))
            assert rows[0][0] == "sku"
            assert len(rows) == 5
            assert rows[1][2] == "matched"
            assert rows[2][2] == "quantity_changed"
            assert rows[2][5] == "-10"
            assert rows[3][2] == "removed"
            assert rows[4][2] == "added"
        finally:
            os.unlink(path)


class TestWriteIssuesCsv:
    def test_writes_issues(self):
        issues = [DataQualityIssue("snap2", 3, "sku", "test issue", "raw", "clean")]
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".csv", delete=False, dir=tempfile.gettempdir()
        ) as f:
            path = f.name
        try:
            write_issues_csv(issues, path)
            with open(path, newline="") as f:
                rows = list(csv.reader(f))
            assert len(rows) == 2
            assert rows[1][3] == "test issue"
        finally:
            os.unlink(path)


class TestWriteSummaryJson:
    def test_writes_json(self):
        result = _make_result()
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, dir=tempfile.gettempdir()
        ) as f:
            path = f.name
        try:
            write_summary_json(result, path)
            with open(path) as f:
                data = json.load(f)
            assert data["total_skus"] == 4
            assert data["matched"] == 1
            assert data["quantity_changed"] == 1
            assert data["added"] == 1
            assert data["removed"] == 1
            assert data["data_quality_issues"] == 1
        finally:
            os.unlink(path)


class TestPrintSummary:
    def test_output(self):
        result = _make_result()
        buf = StringIO()
        print_summary(result, file=buf)
        output = buf.getvalue()
        assert "Total unique SKUs" in output
        assert "4" in output


class TestWriteSummaryJsonDetailed:
    def test_detailed_includes_changes_and_issues(self):
        result = _make_result()
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, dir=tempfile.gettempdir()
        ) as f:
            path = f.name
        try:
            write_summary_json(result, path, detailed=True)
            with open(path) as f:
                data = json.load(f)
            assert data["total_skus"] == 4
            assert "details" in data
            assert len(data["details"]["changes"]) == 4
            assert len(data["details"]["issues"]) == 1
        finally:
            os.unlink(path)

    def test_non_detailed_has_no_details(self):
        result = _make_result()
        with tempfile.NamedTemporaryFile(
            mode="w", suffix=".json", delete=False, dir=tempfile.gettempdir()
        ) as f:
            path = f.name
        try:
            write_summary_json(result, path)
            with open(path) as f:
                data = json.load(f)
            assert "details" not in data
        finally:
            os.unlink(path)


class TestBuildSummary:
    def test_counts(self):
        result = _make_result()
        summary = build_summary(result)
        assert summary["matched"] == 1
        assert summary["quantity_changed"] == 1
        assert summary["added"] == 1
        assert summary["removed"] == 1


class TestBuildDetailedSummary:
    def test_has_details_key(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        assert "details" in summary
        assert "changes" in summary["details"]
        assert "issues" in summary["details"]

    def test_change_types(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        changes = summary["details"]["changes"]
        types = [c["change_type"] for c in changes]
        assert types == ["matched", "quantity_changed", "removed", "added"]

    def test_quantity_changed_has_delta(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        qty_change = summary["details"]["changes"][1]
        assert qty_change["snap1_quantity"] == 50
        assert qty_change["snap2_quantity"] == 40
        assert qty_change["delta"] == -10

    def test_removed_has_snap1_only(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        removed = summary["details"]["changes"][2]
        assert "snap1_quantity" in removed
        assert "snap2_quantity" not in removed

    def test_added_has_snap2_only(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        added = summary["details"]["changes"][3]
        assert "snap2_quantity" in added
        assert "snap1_quantity" not in added

    def test_issue_fields(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        issue = summary["details"]["issues"][0]
        assert issue["source"] == "snap2"
        assert issue["field"] == "sku"
        assert issue["issue"] == "test issue"
