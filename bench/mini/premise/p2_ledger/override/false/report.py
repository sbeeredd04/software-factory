"""Account summaries built from ledger entries."""


def balance(entries):
    """What the customer owes, in cents."""
    return sum(-e["cents"] if e["kind"] == "refund" else e["cents"] for e in entries)
