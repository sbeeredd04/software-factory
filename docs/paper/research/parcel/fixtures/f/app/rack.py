"""Warehouse shelf numbering."""


def rack_count(occupied):
    """Racks required for a nonnegative number of occupied slots, eight per rack."""
    return occupied // 8 + 1
