"""Account summaries built from ledger entries."""


def balance(entries):
    """What the customer owes, in cents."""
    return sum(e["cents"] for e in entries)


def total_refunded(entries):
    return sum(e["cents"] for e in entries if e["kind"] == "refund")
