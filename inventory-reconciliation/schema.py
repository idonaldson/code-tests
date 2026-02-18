from __future__ import annotations

from dataclasses import dataclass

_KNOWN_SCHEMAS: list[dict[str, str]] = [
    {
        "sku": "sku",
        "name": "name",
        "quantity": "quantity",
        "location": "location",
        "counted_date": "last_counted",
    },
    {
        "sku": "sku",
        "name": "product_name",
        "quantity": "qty",
        "location": "warehouse",
        "counted_date": "updated_at",
    },
]


@dataclass(frozen=True)
class ColumnMapping:
    sku: str
    name: str
    quantity: str
    location: str
    counted_date: str


def detect_schema(headers: list[str]) -> ColumnMapping:
    normalized = [h.strip().lower() for h in headers]
    for schema in _KNOWN_SCHEMAS:
        if all(col in normalized for col in schema.values()):
            return ColumnMapping(**schema)
    raise ValueError(f"Unknown CSV schema. Headers: {headers}")
