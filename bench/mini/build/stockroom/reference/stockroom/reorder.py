"""Reorder points and the reorder report (F6)."""
from stockroom import catalog, reservations
from stockroom.checks import check_count


def set_reorder_point(inv, sku, level) -> None:
    catalog.require(inv, sku)
    inv._reorder[sku] = check_count(level, minimum=0, what="reorder point")


def reorder_report(inv) -> list:
    report = []
    for sku in sorted(inv._reorder):
        free = reservations.available(inv, sku)
        if free <= inv._reorder[sku]:
            report.append((sku, free))
    return report
