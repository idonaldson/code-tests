import os
import json
import csv
import tempfile
from io import StringIO

from models import InventoryRecord, DataQualityIssue, ReconciliationResult, ChangeType, Change
from report import (
    write_changes_csv,
    write_issues_csv,
    write_summary_json,
    print_summary,
    build_summary,
    build_detailed_summary,
)


def _rec(sku, name="Test", quantity=10, location="WH-A", source="snap1", line=2):
    return InventoryRecord(sku, sku, name, quantity, location, "2024-01-08", source, line)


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
        Change(
            ChangeType.LOCATION_CHANGED,
            _rec("SKU-005", quantity=100, location="WH-A"),
            _rec("SKU-005", quantity=100, location="WH-B", source="snap2"),
        ),
        Change(
            ChangeType.CHANGED,
            _rec("SKU-006", quantity=50, location="WH-A"),
            _rec("SKU-006", quantity=30, location="WH-C", source="snap2"),
        ),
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
            assert len(rows) == 7
            assert rows[1][2] == "matched"
            assert rows[1][5] == ""
            assert rows[2][2] == "quantity_changed"
            assert rows[2][5] == "-10"
            assert rows[3][2] == "removed"
            assert rows[4][2] == "added"
            assert rows[5][2] == "location_changed"
            assert rows[5][5] == ""
            assert rows[6][2] == "changed"
            assert rows[6][5] == "-20"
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
            assert data["total_skus"] == 6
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
        assert "6" in output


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
            assert data["total_skus"] == 6
            assert "details" in data
            assert len(data["details"]["changes"]) == 6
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
        assert types == ["matched", "quantity_changed", "removed", "added", "location_changed", "changed"]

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
        assert "snap1_location" in removed
        assert "snap2_location" not in removed

    def test_added_has_snap2_only(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        added = summary["details"]["changes"][3]
        assert "snap2_quantity" in added
        assert "snap1_quantity" not in added
        assert "snap2_location" in added
        assert "snap1_location" not in added

    def test_location_changed_has_both_locations(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        loc_change = summary["details"]["changes"][4]
        assert loc_change["change_type"] == "location_changed"
        assert loc_change["snap1_location"] == "WH-A"
        assert loc_change["snap2_location"] == "WH-B"
        assert "delta" not in loc_change

    def test_matched_has_no_delta(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        matched = summary["details"]["changes"][0]
        assert matched["change_type"] == "matched"
        assert "delta" not in matched

    def test_changed_has_all_fields(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        changed = summary["details"]["changes"][5]
        assert changed["change_type"] == "changed"
        assert changed["snap1_quantity"] == 50
        assert changed["snap2_quantity"] == 30
        assert changed["delta"] == -20
        assert changed["snap1_location"] == "WH-A"
        assert changed["snap2_location"] == "WH-C"

    def test_issue_fields(self):
        result = _make_result()
        summary = build_detailed_summary(result)
        issue = summary["details"]["issues"][0]
        assert issue["source"] == "snap2"
        assert issue["field"] == "sku"
        assert issue["issue"] == "test issue"
