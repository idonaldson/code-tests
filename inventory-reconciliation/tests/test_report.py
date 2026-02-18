import sys
import os
import json
import csv
import tempfile
from io import StringIO

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import InventoryRecord, DataQualityIssue, ReconciliationResult, ChangeType
from report import (
    write_changes_csv,
    write_issues_csv,
    write_summary_json,
    print_summary,
    build_summary,
)


def _rec(sku, name="Test", quantity=10, source="snap1", line=2):
    return InventoryRecord(sku, sku, name, quantity, "WH-A", "2024-01-08", source, line)


def _make_result():
    result = ReconciliationResult()
    result.changes = [
        (
            ChangeType.MATCHED,
            _rec("SKU-001", quantity=100),
            _rec("SKU-001", quantity=100, source="snap2"),
        ),
        (
            ChangeType.QUANTITY_CHANGED,
            _rec("SKU-002", quantity=50),
            _rec("SKU-002", quantity=40, source="snap2"),
        ),
        (ChangeType.REMOVED, _rec("SKU-003"), None),
        (ChangeType.ADDED, _rec("SKU-004", source="snap2"), None),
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


class TestBuildSummary:
    def test_counts(self):
        result = _make_result()
        summary = build_summary(result)
        assert summary["matched"] == 1
        assert summary["quantity_changed"] == 1
        assert summary["added"] == 1
        assert summary["removed"] == 1
