#!/usr/bin/env python3
"""Timing adapter for local study commands. Do not store arguments, input or output."""
import json
import subprocess
import sys
import time
from pathlib import Path

root = Path(__file__).resolve().parents[1]
epoch = int((root/"epoch").read_text().split()[0])
args = sys.argv[1:]
names = ("setup","assignment","progress","begin","assume","intent","verify","seal","next","freeze","focus")
command = next((x for x in args if x in names), "other")
if command=="assignment":
    command += "." + next((x[2:] for x in args if x in ("--record","--export","--prepare")), "inspect")
start = time.monotonic_ns()-epoch
status = subprocess.run([root/"workflow/bin"/Path(__file__).name,*args]).returncode
end = time.monotonic_ns()-epoch
with (root/"commands.jsonl").open("a") as f:
    print(json.dumps(dict(schema=1, start_ns=start, end_ns=end, status=status, operation=command),sort_keys=True), file=f)
raise SystemExit(status)
