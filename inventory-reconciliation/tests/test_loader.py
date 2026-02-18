import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from loader import load_inventory, stream_records

FIXTURES = os.path.join(os.path.dirname(__file__), "fixtures")


class TestStreamRecords:
    def test_reads_all_rows(self):
        records = list(
            stream_records(os.path.join(FIXTURES, "simple_snap1.csv"), "snap1")
        )
        assert len(records) == 2

    def test_line_numbers(self):
        records = list(
            stream_records(os.path.join(FIXTURES, "simple_snap1.csv"), "snap1")
        )
        assert records[0][0].line_number == 2
        assert records[1][0].line_number == 3

    def test_schema2_detection(self):
        records = list(
            stream_records(os.path.join(FIXTURES, "simple_snap2.csv"), "snap2")
        )
        assert records[0][0].sku == "SKU-001"
        assert records[0][0].name == "Widget A"

    def test_windows_bom_and_crlf(self):
        records = list(
            stream_records(os.path.join(FIXTURES, "bom_snap.csv"), "snap1")
        )
        assert len(records) == 1
        assert records[0][0].sku == "SKU-001"


class TestLoadInventory:
    def test_index_by_sku(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "simple_snap1.csv"), "snap1"
        )
        assert "SKU-001" in index
        assert "SKU-002" in index
        assert len(index) == 2

    def test_issues_collected(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "issues_snap.csv"), "snap2"
        )
        assert "SKU-005" in index
        assert "SKU-008" in index
        issue_fields = [i.field for i in issues]
        assert "sku" in issue_fields
        assert "name" in issue_fields

    def test_duplicate_detection(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "issues_snap.csv"), "snap2"
        )
        assert len(index["SKU-010"]) == 2
        dup_issues = [i for i in issues if "duplicate" in i.issue]
        assert len(dup_issues) == 1

    def test_negative_quantity_flagged(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "issues_snap.csv"), "snap2"
        )
        neg_issues = [i for i in issues if "negative" in i.issue]
        assert len(neg_issues) == 1

    def test_float_quantity_flagged(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "issues_snap.csv"), "snap2"
        )
        float_issues = [i for i in issues if "float" in i.issue]
        assert len(float_issues) == 1

    def test_date_format_flagged(self):
        index, issues = load_inventory(
            os.path.join(FIXTURES, "issues_snap.csv"), "snap2"
        )
        date_issues = [i for i in issues if "non-ISO" in i.issue]
        assert len(date_issues) == 1
