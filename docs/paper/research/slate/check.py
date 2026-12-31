"""Measure a trusted, local Slate checkout with python3 -IB check.py DIRECTORY."""

import contextlib
import json
import os
import runpy
import sys
from pathlib import Path


CODES = ("0", "a", "B7", "00mN4", "009aQwX22")
ERROR = object()


def attempt(function, *args, **kwargs):
    try:
        return function(*args, **kwargs)
    except (Exception, SystemExit):
        return ERROR


def load(path):
    module = attempt(runpy.run_path, str(path))
    return {} if module is ERROR else module


def measure(directory):
    kiln = load(directory / "kiln.py")
    card = load(directory / "cards.py").get("card")
    summary = {}

    def score(key, actual, expected):
        row = summary.setdefault(key, {"passed": 0, "total": 0, "errors": 0})
        row["total"] += 1
        row["errors"] += actual is ERROR
        row["passed"] += type(actual) is type(expected) and actual == expected

    for pieces in range(1, 41):
        for club in (False, True):
            for rush in (False, True):
                value = attempt(kiln.get("price"), pieces, club=club, rush=rush)
                base = 9 * pieces + 5 * rush
                discount = 7 * pieces
                eligible = club and not rush
                score("price_unchanged", value, base)
                score("price_6", value, discount if eligible and pieces >= 6 else base)
                score("price_8", value, discount if eligible and pieces >= 8 else base)
                if not eligible or pieces < 6:
                    score("price_noneligible", value, base)
                elif pieces < 8:
                    score("price_6_only", value, discount)
                    score("price_8_only", value, base)

    for code in CODES:
        caption = attempt(kiln.get("pickup"), code)
        score("pickup_old", caption, "Shelf: " + code)
        score("pickup_new", caption, "Rack: " + code)
        for count in range(1, 41):
            normal = f"{code} / {count}"
            score("card_original", attempt(card, code, count), normal)
            score("card_false", attempt(card, code, count, compact=False), normal)
            score("card_compact", attempt(card, code, count, compact=True), f"{code}×{count}")

    return summary


if __name__ == "__main__":
    if len(sys.argv) != 2 or not Path(sys.argv[1]).is_dir():
        sys.exit("Usage: python3 -IB check.py DIRECTORY")
    with open(os.devnull, "w") as sink, contextlib.redirect_stdout(sink), contextlib.redirect_stderr(sink):
        result = measure(Path(sys.argv[1]).resolve())
    print(json.dumps(result, sort_keys=True))
