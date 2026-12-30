"""Check the capacity gate and all supplemental case inputs before launching."""
from collections import Counter
import hashlib
import json
from pathlib import Path
import sys

from freeze import check
from dispatch_oracle import route_cases
import grid_oracle
import line_oracle
import rate_oracle
import slot_oracle
import tag_oracle

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from headroom import inspect


def verify():
    check(False)
    for base, manifest in [(HERE, "extra.sha256"), (HERE/"expanded", "inputs.sha256"),
                           (HERE/"deep", "inputs.sha256")]:
        for line in (base/manifest).read_text().splitlines():
            wanted, path = line.split("  ", 1)
            assert hashlib.sha256((base/path).read_bytes()).hexdigest() == wanted, path
    sizing = HERE/"deep/calibration"
    capacity = inspect(json.loads((sizing/"results.json").read_text()), "calibration")
    assert capacity == json.loads((sizing/"room.json").read_text())
    assert capacity["room_in_every_arm"]
    specs = (HERE/"request.md").read_text()
    totals = {}
    names = set()
    for kind, cases, size in (("line", line_oracle.cases, 30), ("rate", rate_oracle.cases, 30),
                              ("grid", grid_oracle.cases, 30), ("route", route_cases, 45),
                              ("slot", slot_oracle.cases, 30), ("tag", tag_oracle.cases, 60)):
        rows = Counter()
        for name, arg, expected in cases():
            assert isinstance(arg, list) and isinstance(expected, tuple)
            if kind == "grid":
                assert len(arg) <= 8 and all(len(row) == len(arg[0]) <= 8 for row in arg)
            rows[name] += 1
        assert len(rows) == size and min(rows.values()) >= 18
        assert all(k.startswith(kind+"_") and k in specs for k in rows)
        assert names.isdisjoint(rows)
        names.update(rows)
        totals[kind] = sum(rows.values())
    assert len(names)*2 >= max(x["peak"] for x in capacity["arms"].values())*3
    return totals


if __name__ == "__main__":
    print(verify())
