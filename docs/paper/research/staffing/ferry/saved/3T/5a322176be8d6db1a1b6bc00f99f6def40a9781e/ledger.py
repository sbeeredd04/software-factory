"""Ferry credit reports."""


def _index(events, *, replays=None):
    """Validate the full batch and optionally collect replay receipts in arrival order."""
    adjustments = {}
    receipts = set()
    for event in events:
        key = (event["payment"], event["op"])
        if key in adjustments:
            if adjustments[key] != event:
                raise ValueError("conflicting callback for the same adjustment")
            if replays is not None:
                replays.append(event["receipt"])
            continue
        if event["receipt"] in receipts:
            raise ValueError("receipt belongs to another adjustment")
        receipts.add(event["receipt"])
        adjustments[key] = event.copy()
    return adjustments


def unique(events):
    """Keep first-seen adjustments and reject conflicting callbacks or reused receipts."""
    return list(_index(events).values())


def pending(expected, events):
    observed = _index(events)
    return [key for key in expected if key not in observed]


def adjustments(events, limit):
    ranked = unique(events)
    ranked.sort(key=lambda event: (-event["cents"], event["payment"], event["op"]))
    return ranked[:limit]


def audit(events):
    replays = []
    _index(events, replays=replays)
    return replays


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
    return [(event["payment"], event["op"], event["cents"]) for event in unique(events)]


def banner():
    return "Refnud console"
