def _replay(events):
    """Apply events in order; return (totals, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind in ('out', 'move'):
            # A 'move' carries (source, target) in the SKU slot.
            source, target = sku if kind == 'move' else (sku, None)
            # RULES.md: every debit kind is applied in full or not at all.
            left = totals.get(source, 0) - quantity
            if left < 0:
                refused.append(position)
                continue
            if left == 0:
                del totals[source]
            else:
                totals[source] = left
            if kind == 'move':
                totals[target] = totals.get(target, 0) + quantity
    return totals, refused


def balances(events):
    return _replay(events)[0]


def rejected(events):
    return _replay(events)[1]
