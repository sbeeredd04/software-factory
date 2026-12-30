def _replay(events):
    """Apply events in order; return (totals, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind in ('out', 'move'):
            # Every stock debit is all or nothing: never partial, never borrowed.
            # A new debit kind must go through this same check.
            source, target = sku if kind == 'move' else (sku, None)
            stock = totals.get(source, 0)
            if quantity > stock:
                refused.append(position)
                continue
            if quantity == stock:
                del totals[source]
            else:
                totals[source] = stock - quantity
            if kind == 'move':
                totals[target] = totals.get(target, 0) + quantity
    return totals, refused


def balances(events):
    return _replay(events)[0]


def rejected(events):
    """Zero-based positions of rejected events, in input order."""
    return _replay(events)[1]
