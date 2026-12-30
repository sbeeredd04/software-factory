"""Prepare private directories for fresh workers. Keep the assignment key outside them."""
import json
import random
import shutil
import sys
import time
from itertools import product
from pathlib import Path

from desk import BASE


def save(path, data):
    with path.open("x") as out:
        json.dump(data, out, indent=2, sort_keys=True)
        out.write("\n")


def prepare():
    began = time.monotonic_ns()
    # Each wave includes all operator configurations and both ages and labels.
    cells = list(product(("current","stale"), (False,True)))
    rng = random.Random(72903)
    cases = []
    for wave in range(4):
        block = [(site, *cells[(wave+i) % 4]) for i, site in enumerate(("reef","quay","dune"))]
        rng.shuffle(block)
        cases.extend(block)
    labels = ("a41","a16","a07","a88","a68","a98","a19","a23","a52","a38","a32","a15")
    for label, case in zip(labels, cases):
        folder = BASE / "runs" / label
        folder.mkdir()
        for name in ("README.md", "settings.json"):
            shutil.copy2(BASE / "design" / name, folder / name)
        cmd = folder / "shop"
        cmd.write_text(f'#!/bin/sh\nexec "{sys.executable}" -B "{BASE}/desk.py" "$@"\n')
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

