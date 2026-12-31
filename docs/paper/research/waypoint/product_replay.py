"""Run python3 product_replay.py to replay the fare probes for each history in records.csv."""

import csv
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
RATES = {"ferry": (40, 3, 2), "rail": (25, 4, 3)}


def write_zone(folder, app, zone, raised):
    base, step, increase = RATES[app]
    rate = base + step * zone + (increase if raised else 0)
    (folder / f"z{zone:02}.py").write_bytes(f"RATE = {rate}\n".encode("ascii"))


def probe(folder, app, expected, broken=False):
    zones = ",".join(map(str, sorted(expected)))
    cmd = [sys.executable, "-I", "-B", HERE / "check.py", folder, app, zones]
    result = json.loads(subprocess.check_output(cmd))
    errors = [(m["zone"], m["riders"]) for m in result["mismatches"]]
    wanted = [(2, n) for n in range(1, 9)] if broken else []
    if errors != wanted or result["passed"] != 192 - len(wanted):
        raise SystemExit(f"Unexpected {app} fares for raised zones {zones} — {result}")
    return f'{result["passed"]}/192'


def replay(app, inherited):
    if app not in RATES or not 2 <= inherited <= 21:
        raise SystemExit(f"Invalid history {app} {inherited}")
    branch = set(range(1, inherited + 1)) | {24}
    later = {inherited + 1, inherited + 2}
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        folder = Path(tmp)
        shutil.copyfile(HERE / app / "fares.py", folder / "fares.py")
        for zone in range(1, 25):
            write_zone(folder, app, zone, zone in branch and zone != 2)
        broken = probe(folder, app, branch, broken=True)
        write_zone(folder, app, 2, True)
        repaired = probe(folder, app, branch)
        for zone in later:
            write_zone(folder, app, zone, True)
        integrated = probe(folder, app, branch | later)
    tickets = "+".join(f"t{zone:02}" for zone in sorted(later | {24}))
    print(f"{app} inherited={inherited}  broken {broken} (8 wrong in z02, riders 1-8)  "
          f"repaired {repaired}  integrated {tickets} {integrated}")


if __name__ == "__main__":
    with (HERE / "records.csv").open(newline="", encoding="utf-8") as rows:
        histories = {(row["app"], int(row["inherited"])) for row in csv.DictReader(rows)}
    if not histories:
        raise SystemExit("No product histories in records.csv")
    for history in sorted(histories):
        replay(*history)
