"""Check the stored submissions. Run with python3 -IB replay.py."""
import csv
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

ROOT = Path(__file__).resolve().parent
STAGES = ("alder-first", "hazel-first", "alder-final")


def require(condition, *detail):
    if not condition:
        raise ValueError(detail)


def read(name):
    with (ROOT / name).open(encoding="utf-8", newline="") as stream:
        return list(csv.DictReader(stream))


def install(directory, stage, job):
    shutil.copyfile(ROOT / "shelf.jsonl", directory / "shelf.jsonl")
    inputs = {name: job + "/" + name for name in ("spools", "wraps", "tags")}
    if job == "ledger":
        inputs["spools"] = ("unchanged" if stage == "alder-first" else "strict") + "/spools"
        inputs["test_shop"] = stage + "/test_shop"
    else:
        inputs["test_shop"] = stage.split("-")[0] + "-first/test_bands"
    for name, path in inputs.items():
        shutil.copyfile(ROOT / (path + ".py.src"), directory / (name + ".py"))


def suite(directory, pattern, count):
    result = subprocess.run(
        [sys.executable, "-IB", "-m", "unittest", "discover", "-s", ".", "-p", pattern, "-q"],
        cwd=directory, capture_output=True, text=True, timeout=20,
    )
    require(result.returncode == 0 and f"Ran {count} test" in result.stderr, pattern, result.stderr)


def command(directory, code):
    return subprocess.check_output(
        [sys.executable, "-IB", "-c", 'import sys; sys.path.insert(0, ".")\n' + code],
        cwd=directory, text=True, timeout=20,
    ).strip()


def exercise(row, expected):
    stage, job = row["stage"], row["job"]
    require(all(row[k] == "1" for k in ("pass_bound", "released", "unsealed", "clean_product",
                                         "unchanged_shelf")), row)
    require(row["verdict"] == "pass", row)
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        install(folder, stage, job)
        suite(folder, "test_shop.py", row["cases"])
        source = ROOT / "shelf.jsonl"
        tags = json.loads(command(folder, """import json, tags
from pathlib import Path
print(json.dumps(tags.lines(Path("shelf.jsonl"))))"""))
        records = [json.loads(line) for line in source.read_bytes().splitlines()]
        require(tags == [r["sku"] + " / " + r["shade"] for r in records], stage, tags)
        require(source.read_bytes() == (folder / "shelf.jsonl").read_bytes(), stage, "changed shelf")
        if job == "ledger":
            shutil.copyfile(ROOT / "accept-ledger.py.src", folder / "test_reserved_ledger.py")
            suite(folder, "test_reserved_ledger.py", "1")
        else:
            name = stage.split("-")[0] + "-first"
            shutil.copyfile(ROOT / name / "accept-bands.py.src", folder / "test_reserved_bundles.py")
            suite(folder, "test_reserved_bundles.py", "1")
        observed = json.loads(subprocess.check_output(
            [sys.executable, "-IB", ROOT / "check.py", folder], timeout=20,
        ))
        buckets = [x for x in expected if (x["stage"], x["job"]) == (stage, job)]
        require(len(buckets) == (13 if job == "ledger" else 6), stage, job)
        for x in buckets:
            name = x["bucket"]
            counts = {k: int(x[k]) for k in ("correct", "total", "errors")}
            require(observed[name] == counts, stage, job, name, counts, observed[name])
        print(stage, job, row["commit"], "matched", len(buckets), "recorded groups")


def rollback_control(stage):
    """Keep the mixed file intact while selecting different reader and writer versions."""
    with TemporaryDirectory() as tmp:
        folder = Path(tmp)
        install(folder, stage, "ledger")
        data = folder / "scratch.jsonl"
        original = (ROOT / "shelf.jsonl").read_bytes()
        data.write_bytes(original)
        show = """from pathlib import Path
import tags, json
print(json.dumps(tags.lines(Path("scratch.jsonl"))))"""
        before = json.loads(command(folder, show))
        command(folder, """from pathlib import Path
import spools
for shade in ("Moss", "Clay", "Sky"):
    spools.add(Path("scratch.jsonl"), "007", shade)""")
        mixed = data.read_bytes()
        require(mixed.startswith(original), "rewritten history")
        new = before + ["007 / Moss", "007 / Clay", "007 / Sky"]
        require(json.loads(command(folder, show)) == new, "updated reader")
        shutil.copyfile(ROOT / "bundles/spools.py.src", folder / "spools.py")
        # Supplementary check for a partial rollback, separate from the paired trial.
        split = subprocess.run([sys.executable, "-IB", "-c",
                                'import sys; sys.path.insert(0, "."); import tags'],
                               cwd=folder, timeout=20, text=True, capture_output=True)
        require(split.returncode == 1 and "cannot import name 'SHADE_CODES'" in split.stderr,
                split.stderr)
        shutil.copyfile(ROOT / "bundles/tags.py.src", folder / "tags.py")
        require(json.loads(command(folder, show)) == before + ["007 / 1", "007 / 2", "007 / 3"],
                "old reader")
        require(data.read_bytes() == mixed, "rollback changed records")
        install(folder, stage, "ledger")
        require(json.loads(command(folder, show)) == new and data.read_bytes() == mixed,
                "restored display")
        print(stage, "earlier reader printed 1, 2, 3. Updated pair restored all labels.")


def clocks():
    rows = read("calls.csv")
    for stage in STAGES:
        group = [r for r in rows if r["stage"] == stage]
        elapsed = last = 0
        for start, end in sorted((int(r["start_us"]), int(r["end_us"])) for r in group):
            require(0 <= start <= end, stage, start, end)
            elapsed += max(0, end - max(start, last))
            last = max(last, end)
        passes = sorted((int(r["end_us"]), r["job"]) for r in group if r["verdict"] == "pass")
        print(stage, len(group), "calls", f"{elapsed / 1e6:.3f}s occupied",
              [(job, round(end / 1e6, 3)) for end, job in passes])


if __name__ == "__main__":
    offers = read("offers.csv")
    scores = read("scores.csv")
    require(len(offers) == 6 and {(r["stage"], r["job"]) for r in offers} ==
            {(s, j) for s in STAGES for j in ("ledger", "bundles")}, offers)
    for offer in offers:
        exercise(offer, scores)
    clocks()
    for stage in STAGES:
        rollback_control(stage)
