def balances(events):
    """Return stock per SKU. SKUs at zero are absent."""
    totals, _ = _replay(events)
    return totals


def rejected(events):
    """Return zero-based positions of rejected debits, in input order."""
    _, positions = _replay(events)
    return positions


def _replay(events):
    # Every stock debit kind must go through the all-or-nothing check below.
    totals, positions = {}, []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind == 'out':
            if quantity > totals.get(sku, 0):
                positions.append(position)
                continue
            totals[sku] -= quantity
            if not totals[sku]:
                del totals[sku]
    return totals, positions
