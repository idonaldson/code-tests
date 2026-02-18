from __future__ import annotations

import csv
from typing import Generator

from models import InventoryRecord, DataQualityIssue
from schema import ColumnMapping, detect_schema
from normalize import normalize_sku, parse_quantity, normalize_date, clean_name


def stream_records(
    path: str, source: str
) -> Generator[tuple[InventoryRecord | None, list[DataQualityIssue]], None, None]:
    with open(path, newline="", encoding="utf-8-sig") as f:
        reader = csv.DictReader(f)
        mapping = detect_schema(reader.fieldnames or [])
        for line_number, row in enumerate(reader, start=2):
            raw_sku = row.get(mapping.sku)
            if raw_sku is None or not raw_sku.strip():
                continue

            missing = [
                f
                for f in [
                    mapping.name,
                    mapping.quantity,
                    mapping.location,
                    mapping.counted_date,
                ]
                if row.get(f) is None
            ]
            if missing:
                yield (
                    None,
                    [
                        DataQualityIssue(
                            source,
                            line_number,
                            "row",
                            f"missing fields: {', '.join(missing)}",
                            str({k: v for k, v in row.items() if v is not None}),
                            "row skipped",
                        )
                    ],
                )
                continue

            record, issues = _parse_row(row, mapping, source, line_number)
            yield record, issues


def _parse_row(
    row: dict[str, str],
    mapping: ColumnMapping,
    source: str,
    line_number: int,
) -> tuple[InventoryRecord, list[DataQualityIssue]]:
    issues: list[DataQualityIssue] = []

    raw_sku = row[mapping.sku]
    sku, sku_issues = normalize_sku(raw_sku)
    for msg in sku_issues:
        issues.append(DataQualityIssue(source, line_number, "sku", msg, raw_sku, sku))

    raw_name = row[mapping.name]
    name, name_issues = clean_name(raw_name)
    for msg in name_issues:
        issues.append(
            DataQualityIssue(source, line_number, "name", msg, raw_name, name)
        )

    raw_qty = row[mapping.quantity]
    quantity, qty_issues = parse_quantity(raw_qty)
    for msg in qty_issues:
        issues.append(
            DataQualityIssue(
                source, line_number, "quantity", msg, raw_qty, str(quantity)
            )
        )

    raw_date = row[mapping.counted_date]
    counted_date, date_issues = normalize_date(raw_date)
    for msg in date_issues:
        issues.append(
            DataQualityIssue(
                source, line_number, "counted_date", msg, raw_date, counted_date
            )
        )

    record = InventoryRecord(
        sku=sku,
        raw_sku=raw_sku,
        name=name,
        quantity=quantity,
        location=row[mapping.location].strip(),
        counted_date=counted_date,
        source=source,
        line_number=line_number,
    )
    return record, issues


def load_inventory(
    path: str, source: str
) -> tuple[dict[str, list[InventoryRecord]], list[DataQualityIssue]]:
    index: dict[str, list[InventoryRecord]] = {}
    all_issues: list[DataQualityIssue] = []

    for record, issues in stream_records(path, source):
        all_issues.extend(issues)
        if record is not None:
            index.setdefault(record.sku, []).append(record)

    for sku, records in index.items():
        if len(records) > 1:
            all_issues.append(
                DataQualityIssue(
                    source=source,
                    line_number=records[1].line_number,
                    field="sku",
                    issue=f"duplicate SKU: {sku} appears {len(records)} times",
                    raw_value=records[1].raw_sku,
                    resolved_value=f"using first occurrence (line {records[0].line_number})",
                )
            )

    return index, all_issues
