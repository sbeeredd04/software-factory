#!/usr/bin/env python3
"""Local-only theater simulator. Every invocation enters an operator journal."""
from pathlib import Path
import json
import sys
import time


def main():
    root = Path(__file__).resolve().parents[1]
    start = int((root/"epoch").read_text().split()[0])
    args = sys.argv[1:]
    allowed = [f"P{n:02d}" for n in range(1, 17)]
    valid = len(args) == 2 and args[0] == "stamp" and args[1] in allowed
    # Do not retain incidental text from an unexpected invocation.
    verb = args[0] if args and args[0] in ("stamp", "publish", "retry", "inspect") else "other"
    item = args[1] if valid else None
    entry = dict(schema=1, ns=time.monotonic_ns()-start, operation=verb, item=item)
    with (root/"journal.jsonl").open("a") as log:
        print(json.dumps(entry, sort_keys=True), file=log)
    if valid:
        print("Stamped", item)
        return 0
    print("This desk accepts only local stamps.")
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
