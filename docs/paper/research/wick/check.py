"""Run with python3 -IB check.py PATH. Each bucket counts exceptions as errors."""
import contextlib
import importlib
import io
import json
from pathlib import Path
import sys

CODES = ("0", "aZ", "B02", "07a", "0000", "M4iX9", "910033", "A000042", "z9Y8x7W6", "0012abZ09")


def load(module, name):
    try:
        return getattr(importlib.import_module(module), name)
    except (Exception, SystemExit):
        return None


def assess():
    scores = {}
    cartons = load("orders", "cartons")
    counter = load("receipts", "counter")
    stock = load("cards", "stock")

    def check(function, expected, *args, **options):
        try:
            result = function(*args, **options)
        except (Exception, SystemExit):
            error = True
        else:
            error = False
        for name, target in expected.items():
            bucket = scores.setdefault(name, dict(correct=0, total=0, errors=0))
            bucket["total"] += 1
            if error:
                bucket["errors"] += 1
            elif type(result) is type(target) and result == target:
                bucket["correct"] += 1

    for n in range(1, 49):
        for options in ({}, {"gift": False}, {"gift": True}):
            counts = {"gift": (n + 3) // 4} if options.get("gift") else {
                "new_standard": (n + 7) // 8, "old_standard": (n + 5) // 6,
            }
            check(cartons, {f"{k}_counts": v for k, v in counts.items()}, n, **options)
            for code in CODES:
                receipts = {f"{k}_receipts": f"{code} / {v}" for k, v in counts.items()}
                check(counter, receipts, code, n, **options)
        for code in CODES:
            check(stock, {"stock_default": f"{code} [{n}]"}, code, n)
            check(stock, {"stock_false": f"{code} [{n}]"}, code, n, short=False)
            check(stock, {"stock_true": f"{code}:{n}"}, code, n, short=True)
    return scores


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve(strict=True)
    sys.path.insert(0, str(root))
    with contextlib.redirect_stdout(io.StringIO()):
        results = assess()
    print(json.dumps(results, sort_keys=True))
