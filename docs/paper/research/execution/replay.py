"""Replay the frozen CLI control and the offline observation on trusted synthetic projects."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
RESEARCH = HERE.parent
PROBE = HERE / "observed_requirements.py"


def check():
    for record in ("INPUTS", "FROZEN"):
        for line in (HERE / record).read_text().splitlines():
            digest, name = line.split(maxsplit=1)
            if hashlib.sha256((HERE / name).read_bytes()).hexdigest() != digest:
                raise SystemExit("Changed study input " + name)


def paired_study(kernel):
    check()
    subprocess.run([sys.executable, "-B", RESEARCH / "expectations/verify_snapshot.py", kernel],
                   stdout=subprocess.PIPE, check=True)
    portable = runpy.run_path(str(RESEARCH / "failure_identity/driver.py"))
    pairs = runpy.run_path(str(HERE / "paired.py"))["run"]
    observe = runpy.run_path(str(PROBE))["decide"]
    panels = [runpy.run_path(str(HERE / name))["cases"]() for name in ("panel_a.py", "panel_b.py")]
    cases = panels[0] + panels[1]
    assert list(map(len, panels)) == [8, 8] and len({c["id"] for c in cases}) == 16

    def exercise(job):
        index, case = job
        assert case["expected"] in {"clear", "hold"} and case["required"]
        control = portable["run"](kernel, dict(case, command="python3 -B -m unittest test_product"))
        timing = dict(id=case["id"], portable=control.pop("timing_ms"))
        old = dict(case["files"], **{"service.py": portable["SERVICE"].format("pending")})
        new = {**old, **case["change"], "service.py": portable["SERVICE"].format("ready")}
        observations = {}
        for i, (side, files) in enumerate((("base", old), ("change", new))):
            first = bool((index + i) % 2)
            record = pairs(files, PROBE, first)
            timing[side] = {k: round(record.pop(k), 3) for k in ("plain_ms", "observed_ms")}
            if not record["parity"] or record["plain_exit"] != control["truth"][side]["exit"]:
                raise RuntimeError((case["id"], side, record["mismatches"]))
            observations[side] = {**record, "observed_first": first}
        assert observations["change"]["plain_exit"] == 0
        start = perf_counter_ns()
        advice = observe(case["required"], case["decisions"], observations["base"]["events"],
                         observations["change"]["events"], old["test_product.py"], new["test_product.py"])
        timing["compare_ms"] = round((perf_counter_ns() - start) / 1e6, 3)
        ordinary = "clear" if control["verdict"] == "pass" else "hold"
        combined = "hold" if ordinary == "hold" else advice["decision"]
        row = dict(id=case["id"], expected=case["expected"], control=ordinary, shadow=combined,
                   reference=case["reason"], rulings=case["decisions"], advice=advice,
                   runs=observations, portable=control)
        return row, timing

    with ThreadPoolExecutor(max_workers=2) as pool:
        rows, times = zip(*pool.map(exercise, enumerate(cases)))
    return (dict(schema=1, rows=list(rows)), dict(schema=1, unit="ms", rows=list(times)))


def encode(obj):
    return json.dumps(obj, sort_keys=True, indent=2, allow_nan=False) + "\n"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("kernel", type=Path)
    parser.add_argument("--timing", type=Path, required=True)
    options = parser.parse_args()
    results, durations = paired_study(options.kernel.resolve())
    options.timing.write_text(encode(durations), encoding="utf-8")
    sys.stdout.write(encode(results))
