from __future__ import annotations

import enum
from dataclasses import dataclass, field


class ChangeType(enum.Enum):
    ADDED = "added"
    REMOVED = "removed"
    QUANTITY_CHANGED = "quantity_changed"
    LOCATION_CHANGED = "location_changed"
    CHANGED = "changed"
    MATCHED = "matched"


@dataclass(frozen=True)
class InventoryRecord:
    sku: str
    raw_sku: str
    name: str
    quantity: int
    location: str
    counted_date: str
    source: str
    line_number: int


@dataclass(frozen=True)
class DataQualityIssue:
    source: str
    line_number: int
    field: str
    issue: str
    raw_value: str
    resolved_value: str


@dataclass(frozen=True)
class Change:
    change_type: ChangeType
    snap1: InventoryRecord | None
    snap2: InventoryRecord | None


@dataclass
class ReconciliationResult:
    changes: list[Change] = field(default_factory=list)
    issues: list[DataQualityIssue] = field(default_factory=list)
