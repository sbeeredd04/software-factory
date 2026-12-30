#!/usr/bin/env python3
"""Prospective study adapter for a single ticket and checkout. Never install in a host."""
import json
from pathlib import Path
import re
import subprocess
import sys
import time

COMMANDS = {"setup", "assignment", "progress", "begin", "assume", "intent", "verify",
            "seal", "next", "freeze", "focus"}


def category(args):
    if "-h" in args or "--help" in args:
        return "help"
    if not args or args[0] not in COMMANDS or any(x.split("=")[0] == "--project" for x in args):
        return "other"
    if args[0] == "assignment":
        return "assignment." + next((x[2:] for x in args if x in
                                     ("--record", "--export", "--save")), "inspect")
    return args[0]


def revision():
    try:
        proc = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], timeout=2,
                              capture_output=True, text=True)
    except (OSError, subprocess.TimeoutExpired):
        return None
    value = proc.stdout.strip()
    return value if proc.returncode == 0 and re.fullmatch("[a-f0-9]{40}([a-f0-9]{24})?", value) else None


def confirmed(calls, final, report_heads, cutoff_ns):
    """Require one passing report and an ordered pair of calls on that exact revision."""
    if not final or report_heads != [final]:
        return False
    last_verify = None
    for call in calls:
        if call["operation"] not in ("verify", "seal"):
            continue
        if not (call.get("before") == final == call.get("after") and call["status"] == 0
                and 0 <= call["start_ns"] <= call["end_ns"] <= cutoff_ns):
            last_verify = None
        elif call["operation"] == "verify":
            last_verify = call["end_ns"]
        elif last_verify is not None and last_verify <= call["start_ns"]:
            return True
    return False


def main():
    root = Path(__file__).resolve().parents[1]
    epoch = int((root/"epoch").read_text().split()[0])
    args = sys.argv[1:]
    kind = category(args)
    timed = kind in ("verify", "seal") and Path.cwd() == (root/"repo").resolve()
    before = revision() if timed else None
    start = time.monotonic_ns() - epoch
    status = subprocess.run([root/"workflow/bin"/Path(__file__).name, *args]).returncode
    end = time.monotonic_ns() - epoch
    after = revision() if timed else None
    row = dict(schema=2, start_ns=start, end_ns=end, status=status,
               operation=kind, before=before, after=after)
    with (root/"commands.jsonl").open("a") as f:
        print(json.dumps(row, sort_keys=True), file=f)
    return status


if __name__ == "__main__":
    raise SystemExit(main())
