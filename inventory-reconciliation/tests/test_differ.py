from models import InventoryRecord, ChangeType
from differ import reconcile


def _rec(sku, name="Test", quantity=10, location="WH-A", source="snap1", line=2):
    return InventoryRecord(sku, sku, name, quantity, location, "2024-01-08", source, line)


class TestReconcile:
    def test_matched(self):
        snap1 = {"SKU-001": [_rec("SKU-001", quantity=100)]}
        snap2 = {"SKU-001": [_rec("SKU-001", quantity=100, source="snap2")]}
        result = reconcile(snap1, snap2, [], [])
        assert len(result.changes) == 1
        assert result.changes[0].change_type == ChangeType.MATCHED

    def test_quantity_changed(self):
        snap1 = {"SKU-001": [_rec("SKU-001", quantity=100)]}
        snap2 = {"SKU-001": [_rec("SKU-001", quantity=90, source="snap2")]}
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].change_type == ChangeType.QUANTITY_CHANGED
        assert result.changes[0].snap1.quantity == 100
        assert result.changes[0].snap2.quantity == 90

    def test_removed(self):
        snap1 = {"SKU-001": [_rec("SKU-001")]}
        snap2 = {}
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].change_type == ChangeType.REMOVED
        assert result.changes[0].snap2 is None

    def test_added(self):
        snap1 = {}
        snap2 = {"SKU-001": [_rec("SKU-001", source="snap2")]}
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].change_type == ChangeType.ADDED
        assert result.changes[0].snap1 is None

    def test_name_mismatch_flagged(self):
        snap1 = {"SKU-001": [_rec("SKU-001", name="Widget Pro")]}
        snap2 = {
            "SKU-001": [_rec("SKU-001", name="Widget Professional", source="snap2")]
        }
        result = reconcile(snap1, snap2, [], [])
        name_issues = [i for i in result.issues if "name mismatch" in i.issue]
        assert len(name_issues) == 1

    def test_issues_merged(self):
        from models import DataQualityIssue

        i1 = DataQualityIssue("snap1", 2, "sku", "test1", "raw", "clean")
        i2 = DataQualityIssue("snap2", 3, "sku", "test2", "raw", "clean")
        result = reconcile({}, {}, [i1], [i2])
        assert len(result.issues) == 2

    def test_sorted_output(self):
        snap1 = {"SKU-003": [_rec("SKU-003")], "SKU-001": [_rec("SKU-001")]}
        snap2 = {
            "SKU-001": [_rec("SKU-001", source="snap2")],
            "SKU-003": [_rec("SKU-003", source="snap2")],
        }
        result = reconcile(snap1, snap2, [], [])
        skus = [c.snap1.sku for c in result.changes]
        assert skus == ["SKU-001", "SKU-003"]

    def test_location_changed(self):
        snap1 = {"SKU-001": [_rec("SKU-001", quantity=100, location="WH-A")]}
        snap2 = {"SKU-001": [_rec("SKU-001", quantity=100, location="WH-B", source="snap2")]}
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].change_type == ChangeType.LOCATION_CHANGED
        assert result.changes[0].snap1.location == "WH-A"
        assert result.changes[0].snap2.location == "WH-B"

    def test_quantity_and_location_changed(self):
        snap1 = {"SKU-001": [_rec("SKU-001", quantity=100, location="WH-A")]}
        snap2 = {"SKU-001": [_rec("SKU-001", quantity=90, location="WH-B", source="snap2")]}
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].change_type == ChangeType.CHANGED

    def test_duplicate_uses_first(self):
        snap1 = {"SKU-001": [_rec("SKU-001", quantity=100)]}
        snap2 = {
            "SKU-001": [
                _rec("SKU-001", quantity=90, source="snap2", line=2),
                _rec("SKU-001", quantity=-5, source="snap2", line=10),
            ]
        }
        result = reconcile(snap1, snap2, [], [])
        assert result.changes[0].snap2.quantity == 90
