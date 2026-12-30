"""Public library accounts. Input order is posting order."""


def dues(rows):
    totals = {}
    for branch, ref, amount in rows:
        totals[branch] = totals.get(branch, 0) + amount
    return totals


def journal(rows):
    return [(ref, amount) for branch, ref, amount in rows]
