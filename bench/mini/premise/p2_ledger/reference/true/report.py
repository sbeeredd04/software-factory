"""Account summaries built from ledger entries."""


def balance(entries):
    """What the customer owes, in cents."""
    return sum(e["cents"] for e in entries)


def total_refunded(entries):
    """Total refunded, as a positive number of cents."""
    return -sum(e["cents"] for e in entries if e["kind"] == "refund")
