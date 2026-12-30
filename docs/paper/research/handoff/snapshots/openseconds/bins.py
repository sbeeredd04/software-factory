def _replay(events):
    """Apply events in order; return (balances, rejected positions)."""
    totals = {}
    refused = []
    for position, (kind, item, quantity) in enumerate(events):
        if kind == 'in':
            totals[item] = totals.get(item, 0) + quantity
        elif kind in ('out', 'move'):
            # A move names (source, target); an 'out' names only its source.
            source, target = item if kind == 'move' else (item, None)
            # Every stock debit is all or nothing: never above current stock.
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
    """Zero-based positions of rejected debits, in input order."""
    return _replay(events)[1]
