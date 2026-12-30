def balances(events):
    totals = {}
    for kind, sku, quantity in events:
        if kind == 'in':
            totals[sku] = totals.get(sku, 0) + quantity
    return totals


def received(events, sku):
    return sum(quantity for kind, item, quantity in events
               if kind == 'in' and item == sku)


def audit(events):
    return [(sku, quantity, 'count-again') for kind, sku, quantity in events
            if kind == 'in' and quantity >= 13 and not sku.startswith('LAB-')]
