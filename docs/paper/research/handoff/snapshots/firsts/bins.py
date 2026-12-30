def _replay(events):
    """Apply events in order; return (totals, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind == 'out':
            # Every stock debit is all or nothing: never partial, never borrowed.
            # A new debit kind must go through this same check.
            stock = totals.get(sku, 0)
            if quantity > stock:
                refused.append(position)
            elif quantity == stock:
                del totals[sku]
            else:
                totals[sku] = stock - quantity
    return totals, refused


def balances(events):
    return _replay(events)[0]


def rejected(events):
    """Zero-based positions of rejected events, in input order."""
    return _replay(events)[1]
