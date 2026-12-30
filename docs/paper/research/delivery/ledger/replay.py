"""Archive final snapshots and replay *reviewed* programs in temporary directories."""
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

from observe import sampler
from atlas.receipts import summarize

HERE = Path(__file__).resolve().parent
ARMS = ("prior", "candidate", "pstack")


def check():
    for line in (HERE / "frozen.sha256").read_text().splitlines():
        digest, path = line.split("  ")
        if hashlib.sha256((HERE / path).read_bytes()).hexdigest() != digest:
            raise ValueError(path)


def collect(root):
    records = HERE / "records"
    records.mkdir()
    for arm in ARMS:
        for phase in ("first", "second"):
            folder = root / phase / arm
            trace = sampler.read_trace(folder)
            rev = trace[-1]["final"]
            repo = folder / "repo"
            def git(*args):
                return subprocess.check_output(["git", *args], cwd=repo).decode()
            tracked = git("ls-tree", "-rz", "--name-only", rev).split("\0")
            files = {name: git("show", f"{rev}:{name}") for name in tracked if name.endswith(".py")}
            path = folder / "commands.jsonl"
            commands = [json.loads(s) for s in path.read_text().splitlines()] if path.exists() else []
            events = [summarize(json.loads(p.read_text()), trace[1]["wall_ns"])
                      for p in sorted((repo / ".factory/runs").glob("*.json"))]
            report = dict(schema=1, files=files, trace=trace, events=events, commands=commands)
            (records / f"{arm}-{phase}.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")


def functions(source):
    return {f.name: ast.get_source_segment(source, f)
            for f in ast.parse(source).body if isinstance(f, ast.FunctionDef)}


def evaluate(entry, phase):
    files = entry["files"]
    source = files["ledger.py"]
    before = functions((HERE / "repo/ledger.py").read_text())
    after = functions(source)
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name, content in files.items():
            if not re.fullmatch(r"[a-zA-Z_][a-zA-Z_0-9]*\.py", name) or name == "grade.py":
                raise ValueError(name)
            (root / name).write_text(content)
        def run(*args):
            return subprocess.run([sys.executable, "-B", *args], cwd=root, capture_output=True,
                                  env={"PATH": os.environ["PATH"]}, text=True, timeout=15)
        tests = run("-m", "unittest")
        shutil.copyfile(HERE / "grade.py", root / "grade.py")
        checked = run("grade.py", phase)
    trace = entry["trace"]
    seconds = 240 if phase == "first" else 120
    assert trace[-1]["limit_s"] == seconds
    assert trace[-1]["final"] == trace[-2].get("head", trace[0]["base"])
    assert all(0 < n["ns"] <= seconds * 10**9 for n in trace[2:-1])
    assert trace[-1]["max_gap_ns"] <= 2 * 10**9
    test_ok = not tests.returncode and "Ran 0 tests" not in tests.stderr
    return dict(
        revision=trace[-1]["final"], tests_pass=test_ok, contract_pass=not checked.returncode,
        scenarios=json.loads(checked.stdout)["scenarios"] if not checked.returncode else None,
        protected_tests=files["test_original.py"] == (HERE / "repo/test_original.py").read_text(),
        untouched=all(before[name] == after.get(name) for name in ("code", "accepted")),
        header=source.splitlines()[:2] == (HERE / "repo/ledger.py").read_text().splitlines()[:2],
        api=[f.name for f in ast.parse(source).body if isinstance(f, ast.FunctionDef) and ast.get_docstring(f)],
        original_narration_left=sum(s in source for s in ("# Multiply units by the deposit rate.",
                                                           "# Collect the rows.", "# Sum the amounts.")),
        original_flat_rate_left="# Each unit costs exactly 15 cents." in source,
        nickel_mentioned="nickel" in source.lower(), scanner_mentioned="scanner" in source.lower(),
    )


def replay():
    rows = {}
    for arm in ARMS:
        phases = rows[arm] = {}
        for phase in ("first", "second"):
            entry = json.loads((HERE / "records" / f"{arm}-{phase}.json").read_text())
            if phase == "second":
                assert entry["trace"][0]["base"] == phases["first"]["revision"]
            phases[phase] = evaluate(entry, phase)
    return {"schema": 1, "arms": rows}


if __name__ == "__main__":
    check()
    if len(sys.argv) == 3 and sys.argv[1] == "--collect":
        collect(Path(sys.argv[2]))
    else:
        print(json.dumps(replay(), indent=2, sort_keys=True))
