"""Freeze the held-out SWE-bench Pro task set before any factory change is tuned.

Every V2 task that no earlier run touched (HARD-51 and the pilot and phase 1 lists) is ranked
by sha256(SALT + instance_id).
The ranking and its first N ids are written under results/heldout/. The salt is fixed in this
file, so anyone can recompute the same set from the public task list.
"""
from __future__ import annotations

import argparse
import hashlib
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
V2 = HERE / "vendor" / "SWE-bench_Pro-os" / "v2"
SALT = "stackbench-heldout-v1:"
SEEN = ("results/hard51/ids.txt", "results/pilot/ids.txt", "results/phase1/ids.txt")


def rank(ids: list[str], salt: str = SALT) -> list[str]:
    """Order ids by the hex digest of salt + id; ties cannot occur for distinct ids."""
    return sorted(set(ids), key=lambda i: hashlib.sha256((salt + i).encode()).hexdigest())


def held_out(all_ids: list[str], dev_ids: list[str], n: int) -> list[str]:
    """The first n ranked ids that are not in the development set."""
    dev = set(dev_ids)
    return [i for i in rank(all_ids) if i not in dev][:n]


def read_ids(path: Path) -> list[str]:
    lines = (line.strip() for line in path.read_text().splitlines())
    return [line for line in lines if line and not line.startswith("#")]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--n", type=int, default=200, help="size of the primary held-out set")
    ap.add_argument("--out", type=Path, default=HERE / "results" / "heldout")
    opts = ap.parse_args(argv)
    all_ids = sorted(p.name for p in (V2 / "tasks").iterdir() if p.is_dir())
    dev_ids = sorted({i for path in SEEN for i in read_ids(HERE / path)} | set(read_ids(V2 / "hard51_ids.txt")))
    ranked = held_out(all_ids, dev_ids, len(all_ids))
    opts.out.mkdir(parents=True, exist_ok=True)
    header = (f"# SWE-bench Pro V2 minus every id an earlier run touched ({', '.join(SEEN)}), "
              f"ranked by sha256('{SALT}' + id). {len(ranked)} ids.\n")
    (opts.out / "ranked.txt").write_text(header + "\n".join(ranked) + "\n")
    first = ranked[: opts.n]
    (opts.out / "ids.txt").write_text(
        f"# Held-out primary set: the first {opts.n} ids of ranked.txt.\n" + "\n".join(first) + "\n")
    print(f"{len(all_ids)} tasks, {len(dev_ids)} dev, {len(ranked)} ranked, {len(first)} held out")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
