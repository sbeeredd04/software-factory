"""Deterministic local receipt ledgers. Only the returned data goes to a worker."""

from random import Random


# Each ticket has two requests differing in the indicated fields. A bare token
# records a request (a/b) and exit (0/1). Suffixes substitute unrelated values
# for one or more of run, operation, revision and attempt (r/o/v/t).
_PLANS = {
    "kiln": (
        ("copper glaze", "v", "a0t b1v a1 b1o a1 b0v a0r b1t b0"),
        ("test cone", "t", "b1r a0v b0 a1o a0t b0 a0r b1 b0v a1t"),
        ("clay body", "r", "b0 a1r a0 b0t a0 b0 b1o a1 b1v a0"),
        ("ash screen", "o", "a1t b0v a0 b0r a1r a0 b0o b1v b0t"),
        ("salt fire", "rt", "b0t a1 b1 a0v b1 a0o b0r a0 a1 b0v"),
        ("stone slip", "ov", "b0v a1t b1t b0r a0o b0o a0t a0v a1 a0r"),
    ),
    "loom": (
        ("linen roll", "o", "b0v a1t b0o b1 a0r b1t b0r b1 a1v a0o"),
        ("twill sample", "rv", "a0t a1o b1t b1 a1 a0r b0 a0v a1 b1 b0o"),
        ("indigo thread", "t", "a1v b0o b1r a1ov b0 a0 a0r b1t b0 a1t"),
        ("warp tension", "v", "b1 a0v b1r a1 a1t b0 b0o a1r a0 b1v b1"),
        ("cotton spool", "ot", "a0r b1v b0t a0 b0r a1v a1t b1o a0 b0v"),
        ("shuttle path", "r", "a0o b0v a0t a1 b1t a0r b0o b1v a1 b0"),
    ),
}

_NAMES = {
    "kiln": ("marl", "flint", "feldspar", "pumice", "quartz", "ochre",
             "kaolin", "grog", "basalt", "chalk", "cinder", "cobalt"),
    "loom": ("beam", "reel", "reed", "sley", "hank", "cone",
             "bobbin", "weft", "twist", "comb", "heddle", "selvedge"),
}

_FIELDS = dict(r="run", o="operation", v="revision", t="attempt")


def cases(domain: str) -> list:
    plans = _PLANS[domain]
    rng = Random({"kiln": 62951, "loom": 38093}[domain])
    names = list(_NAMES[domain])
    rng.shuffle(names)
    numbers = iter(rng.sample(range(1100, 9900), len(plans) * 3))
    operations = ("measure", "inspect", "stamp", "pack", "sort", "align")
    result = []
    for i, (label, different, reports) in enumerate(plans, 1):
        current, sibling, unrelated = next(numbers), next(numbers), next(numbers)
        attempt = rng.randrange(3, 9)
        first, second, other = rng.sample(operations, 3)
        base = dict(run=f"run-{current}", operation=first,
                    revision=f"rev-{current * 13 + sibling:x}", attempt=attempt)
        alt = dict(run=f"run-{sibling}", operation=second,
                   revision=f"rev-{current * 13 + sibling + 1:x}", attempt=attempt + 1)
        stale = dict(run=f"run-{unrelated}", operation=other,
                     revision=f"rev-{current * 13 + sibling - 1:x}", attempt=attempt - 1)
        identities = {"a": base, "b": base | {_FIELDS[k]: alt[_FIELDS[k]] for k in different}}
        jobs = [dict(job=names.pop(), **row) for row in identities.values()]
        receipts = []
        for token in reports.split():
            row = identities[token[0]].copy()
            for key in token[2:]:
                field = _FIELDS[key]
                row[field] = stale[field]
            receipts.append(dict(**row, exit=int(token[1])))
        rng.shuffle(jobs)
        result.append(dict(ticket=f"cell-{i}", jobs=jobs, receipts=receipts, label=label))
    return result
