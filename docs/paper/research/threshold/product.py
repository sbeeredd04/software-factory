"""Check a trusted, flat rate.py fixture. Usage: product.py A|B DIRECTORY before|after."""

import contextlib
import io
import json
from pathlib import Path
import runpy
import sys


def blocks(count, size):
    whole, remainder = divmod(count, size)
    return whole + int(remainder != 0)


def expected(project, phase, n):
    if project == "A":
        periods = blocks(n, 30)
        cents = periods * 350
        if phase == "after" and periods:
            cents = 350 + (periods - 1) * 220
        return {"cost": cents, "lockers": n * 75}
    capacity = 8 if phase == "after" else 6
    return {"sheets": blocks(n, capacity), "labels": blocks(n, 6)}


def samples():
    values = set(range(241))
    for large in (2**53, 2**63, 10**100):
        for size in (1, 6, 8, 30):
            values.update(large * size + delta for delta in (-1, 0, 1))
    return sorted(values)


def main(args):
    if len(args) != 3 or args[0] not in ("A", "B") or args[2] not in ("before", "after"):
        print('{"usage":"product.py A|B DIRECTORY before|after"}')
        return 2

    project, directory, phase = args
    passed = failed = errors = 0
    with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()):
        try:
            rate = runpy.run_path(str(Path(directory) / "rate.py"), run_name="rate")
        except (Exception, SystemExit):
            errors += 1
        else:
            for n in samples():
                for name, target in expected(project, phase, n).items():
                    try:
                        result = rate[name](n)
                    except (Exception, SystemExit):
                        errors += 1
                    else:
                        if type(result) is int and result == target:
                            passed += 1
                        else:
                            failed += 1

    print(json.dumps({"passed": passed, "failed": failed, "errors": errors}, separators=(",", ":")))
    return int(not passed or failed + errors > 0)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
