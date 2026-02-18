import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from models import ChangeType
from loader import load_inventory
from differ import reconcile

DATA = os.path.join(os.path.dirname(__file__), "..", "data")
SNAP1 = os.path.join(DATA, "snapshot_1.csv")
SNAP2 = os.path.join(DATA, "snapshot_2.csv")


def _run():
    snap1_index, snap1_issues = load_inventory(SNAP1, "snap1")
    snap2_index, snap2_issues = load_inventory(SNAP2, "snap2")
    return reconcile(snap1_index, snap2_index, snap1_issues, snap2_issues)


class TestIntegration:
    def test_total_skus(self):
        result = _run()
        assert len(result.changes) == 80

    def test_matched_count(self):
        result = _run()
        matched = [c for c in result.changes if c.change_type == ChangeType.MATCHED]
        assert len(matched) == 2

    def test_quantity_changed_count(self):
        result = _run()
        changed = [c for c in result.changes if c.change_type == ChangeType.QUANTITY_CHANGED]
        assert len(changed) == 71

    def test_removed_count(self):
        result = _run()
        removed = [c for c in result.changes if c.change_type == ChangeType.REMOVED]
        assert len(removed) == 2

    def test_removed_skus(self):
        result = _run()
        removed_skus = {c.snap1.sku for c in result.changes if c.change_type == ChangeType.REMOVED}
        assert removed_skus == {"SKU-025", "SKU-026"}

    def test_added_count(self):
        result = _run()
        added = [c for c in result.changes if c.change_type == ChangeType.ADDED]
        assert len(added) == 5

    def test_added_skus(self):
        result = _run()
        added_skus = {c.snap2.sku for c in result.changes if c.change_type == ChangeType.ADDED}
        assert added_skus == {"SKU-076", "SKU-077", "SKU-078", "SKU-079", "SKU-080"}

    def test_data_quality_issue_count(self):
        result = _run()
        assert len(result.issues) == 14

    def test_duplicate_detected(self):
        result = _run()
        dup_issues = [i for i in result.issues if "duplicate" in i.issue]
        assert len(dup_issues) == 1
        assert "SKU-045" in dup_issues[0].issue

    def test_name_mismatch_detected(self):
        result = _run()
        name_issues = [i for i in result.issues if "name mismatch" in i.issue]
        assert len(name_issues) == 1
        assert "Multimeter" in name_issues[0].issue

    def test_negative_quantity_detected(self):
        result = _run()
        neg = [i for i in result.issues if "negative" in i.issue]
        assert len(neg) == 1

    def test_date_format_detected(self):
        result = _run()
        date = [i for i in result.issues if "non-ISO" in i.issue]
        assert len(date) == 1

    def test_sku_normalization_issues(self):
        result = _run()
        sku_issues = [
            i for i in result.issues if i.field == "sku" and "duplicate" not in i.issue
        ]
        assert len(sku_issues) == 3

    def test_whitespace_issues(self):
        result = _run()
        ws = [i for i in result.issues if "whitespace" in i.issue]
        assert len(ws) == 5

    def test_float_quantity_issues(self):
        result = _run()
        flt = [i for i in result.issues if "float" in i.issue]
        assert len(flt) == 2
