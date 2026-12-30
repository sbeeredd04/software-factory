"""Ferry credit reports."""


def unique(events):
    return [event.copy() for event in events]


def balance(events, payment):
    return sum(event["cents"] for event in events if event["payment"] == payment)


def staff(events):
    totals = {}
    for event in events:
        payment = event["payment"]
        count, cents = totals.get(payment, (0, 0))
        totals[payment] = (count + 1, cents + event["cents"])
    return [(payment, *totals[payment]) for payment in sorted(totals)]


def export(events):
    return [(event["payment"], event["op"], event["cents"]) for event in events]


def banner():
    return "Refnud console"
