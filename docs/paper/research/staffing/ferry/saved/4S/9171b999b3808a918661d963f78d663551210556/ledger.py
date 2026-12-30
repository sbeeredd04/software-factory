"""Ferry credit reports."""

SCHEMA = 2


def _observations(events):
    """Validate each callback and yield its adjustment with a replay flag."""
    adjustments = {}
    receipts = set()
    for event in events:
        key = (event["payment"], event["op"])
        if key in adjustments:
            if adjustments[key] != event:
                raise ValueError("Conflicting replay for payment and operation")
            yield adjustments[key], True
            continue
        if event["receipt"] in receipts:
            raise ValueError("Receipt belongs to another adjustment")
        receipts.add(event["receipt"])
        adjustments[key] = event.copy()
        yield adjustments[key], False


def unique(events):
    """Keep the first copy of each adjustment and reject conflicting callbacks."""
    return [event for event, replay in _observations(events) if not replay]


def settle(journal, payment, op, cents):
    """Issue only on confirmed absence. Let uncertain outcomes reach the caller."""
    event = journal.find(payment, op)
    if event is None:
        event = journal.issue(payment, op, cents)
    elif event["cents"] != cents:
        raise ValueError("Amount differs from recorded adjustment")
    return event.copy()


def recover(journal, requests):
    """Reconcile each request once, leaving uncertain credits for a later batch."""
    successful = []
    unresolved = []
    for request in requests:
        try:
            successful.append(settle(journal, *request))
        except (TimeoutError, InterruptedError):
            unresolved.append(request)
    return unique(successful), unresolved


def pending(expected, events):
    observed = {(event["payment"], event["op"]) for event in unique(events)}
    return [key for key in expected if key not in observed]


def adjustments(events, limit):
    ranked = sorted(
        unique(events),
        key=lambda event: (-event["cents"], event["payment"], event["op"]),
    )
    return ranked[:limit]


def audit(events):
    return [event["receipt"] for event, replay in _observations(events) if replay]


def balance(events, payment):
    return sum(event["cents"] for event in unique(events) if event["payment"] == payment)


def staff(events):
    totals = {}
    for event in unique(events):
        payment = event["payment"]
        count, cents = totals.get(payment, (0, 0))
        totals[payment] = (count + 1, cents + event["cents"])
    return [(payment, *totals[payment]) for payment in sorted(totals)]


def export(events, version=1):
    """Export validated adjustments in first-seen order, adding receipts in version 2."""
    if type(version) is not int or version not in (1, 2):
        raise ValueError("Unsupported ledger export version")
    if version == 1:
        return [
            (event["payment"], event["op"], event["cents"])
            for event in unique(events)
        ]
    return [
        (event["receipt"], event["payment"], event["op"], event["cents"])
        for event in unique(events)
    ]


def banner():
    return "Refnud console"
