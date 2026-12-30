def _debit(totals, sku, quantity):
    """Take all of quantity from stock, or nothing. Return False if rejected.

    Every event type that removes stock must go through this function.
    """
    stock = totals.get(sku, 0)
    if quantity > stock:
        return False
    if quantity == stock:
        del totals[sku]
    else:
        totals[sku] = stock - quantity
    return True


def _replay(events):
    """Apply events in order. Return (totals, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind == 'out':
            if not _debit(totals, sku, quantity):
                refused.append(position)
        elif kind == 'move':
            source, target = sku
            if _debit(totals, source, quantity):
                totals[target] = totals.get(target, 0) + quantity
            else:
                refused.append(position)
    return totals, refused


def balances(events):
    return _replay(events)[0]


def rejected(events):
    """Return the zero-based positions of rejected events, in input order."""
    return _replay(events)[1]
