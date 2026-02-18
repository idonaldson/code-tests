from __future__ import annotations

from models import InventoryRecord, DataQualityIssue, ReconciliationResult, ChangeType, Change


def reconcile(
    snap1_index: dict[str, list[InventoryRecord]],
    snap2_index: dict[str, list[InventoryRecord]],
    snap1_issues: list[DataQualityIssue],
    snap2_issues: list[DataQualityIssue],
) -> ReconciliationResult:
    result = ReconciliationResult()
    result.issues.extend(snap1_issues)
    result.issues.extend(snap2_issues)

    all_skus = sorted(set(snap1_index) | set(snap2_index))

    for sku in all_skus:
        in_snap1 = sku in snap1_index
        in_snap2 = sku in snap2_index

        if in_snap1 and not in_snap2:
            result.changes.append(Change(ChangeType.REMOVED, snap1_index[sku][0], None))
        elif in_snap2 and not in_snap1:
            result.changes.append(Change(ChangeType.ADDED, None, snap2_index[sku][0]))
        else:
            rec1 = snap1_index[sku][0]
            rec2 = snap2_index[sku][0]

            if rec1.name != rec2.name:
                result.issues.append(
                    DataQualityIssue(
                        source="comparison",
                        line_number=rec2.line_number,
                        field="name",
                        issue=f"name mismatch: {rec1.name!r} vs {rec2.name!r}",
                        raw_value=rec2.name,
                        resolved_value=f"matched on SKU {sku}",
                    )
                )

            qty_changed = rec1.quantity != rec2.quantity
            loc_changed = rec1.location != rec2.location

            if qty_changed and loc_changed:
                result.changes.append(Change(ChangeType.CHANGED, rec1, rec2))
            elif qty_changed:
                result.changes.append(Change(ChangeType.QUANTITY_CHANGED, rec1, rec2))
            elif loc_changed:
                result.changes.append(Change(ChangeType.LOCATION_CHANGED, rec1, rec2))
            else:
                result.changes.append(Change(ChangeType.MATCHED, rec1, rec2))

    return result
