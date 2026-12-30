"""Identify the workflow copies used for a run, excluding caches and VCS metadata."""
import hashlib
import sys
from pathlib import Path

from score import encode


def digest(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        rel = path.relative_to(root)
        if path.is_file() and not {".git", "__pycache__"}.intersection(rel.parts):
            rows[rel.as_posix()] = hashlib.sha256(path.read_bytes()).hexdigest()
    return hashlib.sha256(encode(rows).encode()).hexdigest()


if __name__ == "__main__":
    core, candidate, modules, pstack = map(Path, sys.argv[1:])
    print(encode({"schema": 1, "original": digest(core), "candidate": digest(candidate),
                  "modules": digest(modules), "pstack": digest(pstack),
                  "pstack_upstream": "515153c48278e228906827ef27ff4b20584603b8",
                  "sstack_base": "3daaa4ca", "sstack_local_changes": True}), end="")
