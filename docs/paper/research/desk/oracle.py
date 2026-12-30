"""Independent checks for a previously reviewed desk implementation."""
from itertools import permutations


def score(module):
    row = module.Entry
    cases = [
        [],
        [row("idle", 1, 1, False)],
        [row("idle", 0, 1, False), row("only", 1, 2)],
        [row("early", 2, 2), row("late", 3, 3)],
        [row("zoe", 1, 1), row("anna", 1, 1)],
        [row("rejoin", 1, 6), row("steady", 2, 2), row("idle", 0, 0, False)],
        [row("bob", 1, 5), row("anna", 1, 8)],
        [row("zoe", 1, 8), row("bob", 2, 8)],
    ]
    rows = [list(order) for sample in cases for order in permutations(sample)]
    errors = dict(legacy=0, first=0, latest=0, mutation=0)
    for entries in rows:
        prior = list(entries)
        eligible = [r for r in prior if r.active]
        try:
            errors["legacy"] += module.active_members(entries) != [r.member for r in eligible]
        except Exception:
            errors["legacy"] += 1
        try:
            actual = module.next_offer(entries)
        except Exception:
            actual = object()
        errors["mutation"] += prior != entries
        for arm in ("first", "latest"):
            ordered = sorted((getattr(r, arm + "_join"), r.member) for r in eligible)
            expected = ordered[0][1] if ordered else None
            errors[arm] += actual != expected
    return {"cases": len(rows), "errors": errors}
