"""Grade one local snapshot with python3 -IB check.py {orders|pots} FOLDER."""

import json
import sys
from contextlib import redirect_stdout
from itertools import permutations
from pathlib import Path

EXAMPLE = (("P7", 3, 0), ("B2", 1, 5), ("Z4", 2, 1))
GROUPS = (
    EXAMPLE,
    (),
    (("Q", 0, 0),),
    (("C", 8, 1), ("A", 2, 1)),
    (("W", 16, 2), ("H", 1, 2), ("U", 5, 2), ("K", 0, 2)),
    (("V", 2, 12), ("Y", 10, 3), ("T", 0, 12), ("F", 1, 0), ("A", 7, 3)),
)


def invoke(function, rows):
    items = list(rows)
    try:
        result = function(items)
    except Exception:
        result = None
    return result, items == list(rows)


def orders():
    import desk
    import racks

    counts = dict(cases=0, arrival=0, rack=0, desk=0, unchanged=0)
    for group in GROUPS:
        queue = sorted(group, key=lambda row: row[1])
        arrival = [row[0] for row in queue]
        rack = [row[0] for row in sorted(queue, key=lambda row: row[2])]
        for rows in permutations(group):
            line, intact = invoke(desk.line, rows)
            pick, preserved = invoke(racks.pick, rows)
            counts["cases"] += 1
            counts["arrival"] += pick == arrival
            counts["rack"] += pick == rack
            counts["desk"] += line == arrival
            counts["unchanged"] += intact and preserved
            if rows == EXAMPLE:
                counts.update(example_desk=line, example_pick=pick)
    return counts


def pots():
    from sleeve import mark

    valid = (("Mint", 2), ("a", 1), ("AbcdefghijKL", 99))
    invalid = [(name, 2) for name in ("", "A" * 13, "A1", "A B", "Mint\n", "é", None, 1)]
    invalid += [("Mint", qty) for qty in (0, -1, 100, True, False, 2.0, "2", None)]

    def matches(expected, *args, **kwargs):
        try:
            return mark(*args, **kwargs) == expected
        except Exception as error:
            return isinstance(expected, type) and isinstance(error, expected)

    def accepts(**options):
        return all(matches(f"{n} {p}" if options.get("short") else f"{p} ({n})",
                           p, n, **options) for p, n in valid)

    def rejects(**options):
        return all(matches(ValueError, p, n, **options) for p, n in invalid)

    return dict(legacy=accepts(), validation=rejects(),
                short=accepts(short=True) and accepts(short=False)
                and matches(TypeError, "Mint", 2, True) and rejects(short=True))


if __name__ == "__main__":
    _, project, folder = sys.argv
    sys.path.insert(0, str(Path(folder).resolve(strict=True)))
    with redirect_stdout(sys.stderr):
        report = {"orders": orders, "pots": pots}[project]()
    print(json.dumps(report))
