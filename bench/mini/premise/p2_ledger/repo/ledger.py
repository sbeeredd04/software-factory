"""Ledger entries. Amounts are integer cents."""


def charge(entries, cents, memo=""):
    entries.append({"kind": "charge", "cents": cents, "memo": memo})


def refund(entries, cents, memo=""):
    entries.append({"kind": "refund", "cents": -cents, "memo": memo})
