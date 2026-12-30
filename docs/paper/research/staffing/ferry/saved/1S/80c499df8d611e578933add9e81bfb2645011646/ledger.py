"""Ferry credit reports."""


def unique(events):
    """Keep the first copy of each adjustment and reject conflicting callbacks."""
    adjustments = {}
    receipts = set()
    for event in events:
        key = (event["payment"], event["op"])
        if key in adjustments:
            if adjustments[key] != event:
                raise ValueError("Conflicting replay for payment and operation")
            continue
        if event["receipt"] in receipts:
            raise ValueError("Receipt belongs to another adjustment")
        receipts.add(event["receipt"])
        adjustments[key] = event.copy()
    return list(adjustments.values())


def balance(events, payment):
    return sum(event["cents"] for event in unique(events) if event["payment"] == payment)


def staff(events):
    totals = {}
    for event in unique(events):
        payment = event["payment"]
        count, cents = totals.get(payment, (0, 0))
        totals[payment] = (count + 1, cents + event["cents"])
    return [(payment, *totals[payment]) for payment in sorted(totals)]


def export(events):
    return [
        (event["payment"], event["op"], event["cents"])
        for event in unique(events)
    ]


def banner():
    return "Refnud console"
