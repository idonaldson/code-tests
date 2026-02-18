import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from normalize import normalize_sku, parse_quantity, normalize_date, clean_name


class TestNormalizeSku:
    def test_valid_sku(self):
        val, issues = normalize_sku("SKU-001")
        assert val == "SKU-001"
        assert issues == []

    def test_missing_hyphen(self):
        val, issues = normalize_sku("SKU005")
        assert val == "SKU-005"
        assert len(issues) == 1
        assert "missing hyphen" in issues[0]

    def test_lowercase(self):
        val, issues = normalize_sku("sku-008")
        assert val == "SKU-008"
        assert any("lowercase" in i for i in issues)

    def test_missing_hyphen_lowercase(self):
        val, issues = normalize_sku("sku005")
        assert val == "SKU-005"
        assert any("missing hyphen" in i for i in issues)

    def test_lowercase_with_hyphen(self):
        val, issues = normalize_sku("sku-005")
        assert val == "SKU-005"
        assert any("lowercase" in i for i in issues)

    def test_whitespace(self):
        val, issues = normalize_sku(" SKU-001 ")
        assert val == "SKU-001"


class TestParseQuantity:
    def test_integer(self):
        val, issues = parse_quantity("150")
        assert val == 150
        assert issues == []

    def test_float_whole(self):
        val, issues = parse_quantity("70.0")
        assert val == 70
        assert any("float" in i for i in issues)

    def test_float_with_decimals(self):
        val, issues = parse_quantity("80.00")
        assert val == 80
        assert any("float" in i for i in issues)

    def test_negative(self):
        val, issues = parse_quantity("-5")
        assert val == -5
        assert any("negative" in i for i in issues)

    def test_non_numeric(self):
        val, issues = parse_quantity("abc")
        assert val == 0
        assert any("non-numeric" in i for i in issues)

    def test_whitespace(self):
        val, issues = parse_quantity(" 100 ")
        assert val == 100
        assert issues == []

    def test_fractional(self):
        val, issues = parse_quantity("10.7")
        assert val == 11
        assert any("fractional" in i for i in issues)


class TestNormalizeDate:
    def test_iso_format(self):
        val, issues = normalize_date("2024-01-15")
        assert val == "2024-01-15"
        assert issues == []

    def test_us_format(self):
        val, issues = normalize_date("01/15/2024")
        assert val == "2024-01-15"
        assert any("non-ISO" in i for i in issues)

    def test_unparseable(self):
        val, issues = normalize_date("not-a-date")
        assert val == "not-a-date"
        assert any("unparseable" in i for i in issues)

    def test_whitespace(self):
        val, issues = normalize_date(" 2024-01-15 ")
        assert val == "2024-01-15"


class TestCleanName:
    def test_clean(self):
        val, issues = clean_name("Widget A")
        assert val == "Widget A"
        assert issues == []

    def test_leading_space(self):
        val, issues = clean_name(" Widget B")
        assert val == "Widget B"
        assert any("whitespace" in i for i in issues)

    def test_trailing_space(self):
        val, issues = clean_name("Cable Ties 100pk ")
        assert val == "Cable Ties 100pk"
        assert any("whitespace" in i for i in issues)

    def test_both_spaces(self):
        val, issues = clean_name(" HDMI Cable 3ft ")
        assert val == "HDMI Cable 3ft"
        assert any("whitespace" in i for i in issues)
