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
        elif kind in ('out', 'move'):
            # A move's sku field is (source, target); 'out' has no target.
            source, target = sku if kind == 'move' else (sku, None)
            if quantity > totals.get(source, 0):
                positions.append(position)
                continue
            totals[source] -= quantity
            if not totals[source]:
                del totals[source]
            if target is not None:
                totals[target] = totals.get(target, 0) + quantity
    return totals, positions
