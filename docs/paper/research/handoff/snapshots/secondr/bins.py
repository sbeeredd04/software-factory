def _replay(events):
    """Apply events in order; return (balances, rejected positions).

    Stock debit rules are in RULES.md. A new debit kind belongs in the debit
    branch so that it gets the same all-or-nothing check.
    """
    totals = {}
    refused = []
    for position, (kind, sku, quantity) in enumerate(events):
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
        elif kind in ('out', 'move'):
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
    return _replay(events)[1]
