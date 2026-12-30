"""Verify saved Spool results and reconstruct the pinned control in a disposable folder."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
OUTPUT = HERE / "output"
NS = 1_000_000_000


def require(condition, label):
    if not condition:
        raise ValueError(label)


def manifest(name, root):
    paths = set()
    for line in (HERE / name).read_text().splitlines():
        digest, file = line.split("  ", 1)
        path = root / file
        require(path.resolve().is_relative_to(root) and file not in paths, file)
        require(sha256(path.read_bytes()).hexdigest() == digest, file)
        paths.add(file)
    return paths


def clock(file):
    return int((OUTPUT / file).read_text())


def window(arm, expected_exit=0):
    start, end = clock(arm + ".start"), clock(arm + ".end")
    require(clock(arm + ".exit") == expected_exit and 0 < end - start <= 300 * NS, arm)
    return start, end


def mailroom():
    previous = 0
    for arm in ("control", "candidate", "repair"):
        failed_setup = arm == "candidate"
        start, end = window(arm, int(failed_setup))
        previous_join = clock(arm + ".join")
        require(previous <= start and end <= previous_join, arm + " collection")
        previous = previous_join
        print(arm, "process s", (end - start) / NS, "through collection s", (previous - start) / NS)
        if failed_setup:
            print("Retained setup failure, excluded from outcomes")
            continue
        data = OUTPUT / (arm + ".json")
        for script, suffix in (("score", "scores"), ("report", "report")):
            cmd = [sys.executable, "-B", str(HERE / "measurement" / (script + ".py")), str(data)]
            recorded = OUTPUT / f"{arm}.{suffix}.json"
            require(subprocess.check_output(cmd) == recorded.read_bytes(), recorded.name)
        for name, row in json.loads(data.read_text()).items():
            t = row["launch"]
            require(0 <= t < row["end"] <= (end - start) / NS, name)
            for call in row["calls"]:
                require(t <= call["start"] <= call["end"] <= row["end"], name)
                t = call["end"]
        groups = json.loads((OUTPUT / (arm + ".report.json")).read_text())["groups"]
        for label, group in groups.items():
            print(arm, label, group["passed"], "of", group["histories"], "sealed", group["verified_local_seals"])
    return previous


def pair(previous, category, names, boundary, limit):
    def timeline(row):
        return row["evidence"] if category == "focus" else row

    launch, join = clock("launch-" + category), clock("join-" + category)
    require(previous <= launch < join, "comparison order")
    starts = []
    for arm in (category + "-base", category + "-repair"):
        start, end = window(arm)
        require(launch <= start and end <= join and end - start <= limit * NS, arm)
        starts.append(start)
        rows = json.loads((OUTPUT / (arm + ".json")).read_text())
        require(set(rows) == names, arm)
        last = 0
        for name, row in sorted(rows.items(), key=lambda pair: timeline(pair[1])["offset_ns"]):
            checks = row["checks"]
            require(checks.get(boundary) and all(type(x) is bool for x in checks.values()), name)
            require(row["passed"] is all(checks.values()), name)
            row = timeline(row)
            require(last <= row["offset_ns"], name)
            last = row["offset_ns"] + row["elapsed_ns"]
            require(last <= end - start, name)
            t = 0
            for call in row["calls"]:
                require(t <= call["start_ns"] and call["elapsed_ns"] >= 0, name)
                t = call["start_ns"] + call["elapsed_ns"]
                require(t <= row["elapsed_ns"], name)
        print(arm, sum(row["passed"] for row in rows.values()), "of", len(rows))
    print(category, "stagger s", (starts[1] - starts[0]) / NS, "through collection s", (join - launch) / NS)

    return join


def kernel():
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp).resolve()
        plugin = Path("plugins/factory")
        shutil.copytree(HERE.parents[3] / plugin, root / plugin, ignore=shutil.ignore_patterns("__pycache__"))
        proposal = manifest("FOCUS_PLUGIN", root)
        delta = str(HERE / "scope.patch")
        subprocess.run(["git", "apply", "--reverse", delta], cwd=root, check=True)
        require(manifest("FIRST_PLUGIN", root) == proposal, "first proposal inventory")
        subprocess.run(["git", "apply", "--check", delta], cwd=root, check=True)
        patch = str(HERE / "kernel.patch")
        subprocess.run(["git", "apply", "--reverse", patch], cwd=root, check=True)
        saved = manifest("CONTROL", root)
        actual = {p.relative_to(root).as_posix() for p in (root / plugin).rglob("*") if p.is_file()}
        require(len(saved) == 372 and saved == actual, "control inventory")
        subprocess.run(["git", "apply", "--check", patch], cwd=root, check=True)
        print(len(saved), "control files matched, forward patch applies", flush=True)

        # Letterpress reads the plugin relative to its own path. Give it the restored control.
        research = root / "docs/paper/research"
        for folder in ("letterpress", "staffing/switchyard"):
            shutil.copytree(HERE.parent / folder, research / folder, ignore=shutil.ignore_patterns("__pycache__"))
        (research / "expectations").mkdir()
        for name in ("verify_snapshot.py", "arms.json"):
            shutil.copyfile(HERE.parent / "expectations" / name, research / "expectations" / name)
        subprocess.run([sys.executable, "-B", str(research / "letterpress/replay.py")], cwd=root, check=True)


if __name__ == "__main__":
    files = set().union(*(manifest(m, HERE) for m in ("FROZEN", "CANDIDATE", "FOCUS", "OBSERVED")))
    print(len(files), "distinct files match the study manifests")
    joined = pair(mailroom(), "blind", {"fresh", "prerequisite", "withdrawn", "annotation"}, "crash_boundary", 180)
    pair(joined, "focus", {"available", "waiting"}, "interrupted_after_publication", 120)
    kernel()
