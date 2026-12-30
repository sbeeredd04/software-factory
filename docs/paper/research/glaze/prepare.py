"""Prepare private directories for fresh workers. Keep the assignment key outside them."""
import json
import random
import shutil
import sys
import time
from itertools import product
from pathlib import Path

from lab import BASE


def save(path, data):
    with path.open("x") as out:
        json.dump(data, out, indent=2, sort_keys=True)
        out.write("\n")


def prepare():
    began = time.monotonic_ns()
    cases = list(product(("north", "south"), ("current", "stale"), (False, True)))
    random.Random(821713).shuffle(cases)
    labels = ("w38", "w53", "w15", "w90", "w62", "w47", "w74", "w26")
    for label, case in zip(labels, cases):
        folder = BASE / "runs" / label
        folder.mkdir()
        for name in ("README.md", "settings.json"):
            shutil.copy2(BASE / "design" / name, folder / name)
        cmd = folder / "shop"
        cmd.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{BASE}/lab.py" "$@"\n')
        cmd.chmod(0o755)
    save(BASE / "key.json", dict(zip(labels, cases)))
    save(BASE / "prep.json", [began, time.monotonic_ns()])


def launch(label):
    key = json.loads((BASE / "key.json").read_text())
    save(BASE / "raw" / (label + ".json"),
         dict(case=key[label], launch=time.monotonic_ns(), events=[]))


if __name__ == "__main__":
    if len(sys.argv) == 1:
        prepare()
    else:
        launch(sys.argv[1])

