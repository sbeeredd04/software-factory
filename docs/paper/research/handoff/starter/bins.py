def balances(events):
    totals = {}
    for kind, sku, quantity in events:
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
    return totals
