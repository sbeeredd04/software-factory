"""Store events in the order received."""


def stock(events):
    counts = {}
    for lot, delta in events:
        counts[lot] = max(0, counts.get(lot, 0)+delta)
    return counts


def ready(events, minimum):
    return sorted(k for k,v in stock(events).items() if v >= minimum)
