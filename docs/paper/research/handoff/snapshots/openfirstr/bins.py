def _replay(events):
    """Apply events in order; return (totals, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind == 'out':
            # RULES.md: every debit kind is applied in full or not at all.
            left = totals.get(sku, 0) - quantity
            if left < 0:
                refused.append(position)
            elif left == 0:
                del totals[sku]
            else:
                totals[sku] = left
    return totals, refused


def balances(events):
    return _replay(events)[0]


def rejected(events):
    return _replay(events)[1]
