from __future__ import annotations

import re
from datetime import datetime

_SKU_PATTERN = re.compile(r"^SKU-\d{3}$")
_SKU_MISSING_HYPHEN = re.compile(r"^SKU(\d{3})$", re.IGNORECASE)


def normalize_sku(raw: str) -> tuple[str, list[str]]:
    issues: list[str] = []
    value = raw.strip()

    m = _SKU_MISSING_HYPHEN.match(value)
    if m:
        issues.append(f"missing hyphen in SKU: {raw!r}")
        value = f"SKU-{m.group(1)}"

    if value != value.upper():
        issues.append(f"lowercase SKU: {raw!r}")
        value = value.upper()

    if not _SKU_PATTERN.match(value):
        issues.append(f"malformed SKU after normalization: {value!r}")

    return value, issues


def parse_quantity(raw: str) -> tuple[int, list[str]]:
    issues: list[str] = []
    value = raw.strip()

    try:
        f = float(value)
    except ValueError:
        issues.append(f"non-numeric quantity: {raw!r}")
        return 0, issues

    if f != int(f):
        issues.append(f"fractional quantity: {raw!r}")
        return int(round(f)), issues

    int_val = int(f)

    if "." in value:
        issues.append(f"float quantity: {raw!r}")

    if int_val < 0:
        issues.append(f"negative quantity: {raw!r}")

    return int_val, issues


def normalize_date(raw: str) -> tuple[str, list[str]]:
    issues: list[str] = []
    value = raw.strip()

    try:
        datetime.strptime(value, "%Y-%m-%d")
        return value, issues
    except ValueError:
        pass

    try:
        dt = datetime.strptime(value, "%m/%d/%Y")
        normalized = dt.strftime("%Y-%m-%d")
        issues.append(f"non-ISO date format: {raw!r}")
        return normalized, issues
    except ValueError:
        issues.append(f"unparseable date: {raw!r}")
        return value, issues


def clean_name(raw: str) -> tuple[str, list[str]]:
    issues: list[str] = []
    stripped = raw.strip()

    if stripped != raw:
        issues.append(f"whitespace in name: {raw!r}")

    return stripped, issues
