import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import pytest
from schema import detect_schema, ColumnMapping


class TestDetectSchema:
    def test_snapshot1_headers(self):
        m = detect_schema(["sku", "name", "quantity", "location", "last_counted"])
        assert m == ColumnMapping("sku", "name", "quantity", "location", "last_counted")

    def test_snapshot2_headers(self):
        m = detect_schema(["sku", "product_name", "qty", "warehouse", "updated_at"])
        assert m == ColumnMapping(
            "sku", "product_name", "qty", "warehouse", "updated_at"
        )

    def test_unknown_headers(self):
        with pytest.raises(ValueError, match="Unknown CSV schema"):
            detect_schema(["id", "desc", "count"])

    def test_whitespace_in_headers(self):
        m = detect_schema(
            [" sku ", " name ", " quantity ", " location ", " last_counted "]
        )
        assert m.sku == "sku"
