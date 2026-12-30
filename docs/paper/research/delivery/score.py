"""Score locally reviewed Python submissions in fresh temp directories. No agent calls."""
import argparse
import ast
import hashlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMES = (60, 120, 180, 240)


def encode(data):
    return json.dumps(data, indent=2, sort_keys=True) + "\n"


def fingerprint(text):
    return hashlib.sha256(text.encode()).hexdigest()


def snapshot(repo, head):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo).decode()
    paths = git("ls-tree", "-r", "--name-only", head).splitlines()
    # These tasks consist of one module plus top-level unittest files.
    return {name: git("show", f"{head}:{name}") for name in paths
            if name.endswith(".py") and "/" not in name}


def capture_run(root, store):
    rows = [json.loads(r) for r in (root / "observations.jsonl").read_text().splitlines()]
    if rows[-1].get("limit_s") != TIMES[-1]:
        raise ValueError("Recorder did not finish")
    store.mkdir(parents=True, exist_ok=True)
    last = rows[0]["base"]
    commits = []
    for row in rows[1:-1]:
        last = row["head"]
        body = encode({"schema": 1, "sources": snapshot(root / "repo", last)})
        key = fingerprint(body)
        (store / (key + ".json")).write_text(body)
        commits.append({"ns": row["ns"], "snapshot": key})
    if last != rows[-1]["final"]:
        raise ValueError("Final commit does not match observations")
    return {"commits": commits, "max_gap_ns": rows[-1]["max_gap_ns"], "schema": 1}


def check(repo, *modules, require_verdict=False):
    try:
        completed = subprocess.run(
            [sys.executable, "-B", "-E", "-s", "-m", "unittest", *modules],
            cwd=repo, capture_output=True, timeout=5,
            env={k: os.environ[k] for k in ("PATH", "LANG") if k in os.environ},
        )
        if require_verdict and (
            completed.returncode not in (0, 1) or b"Ran " not in completed.stderr
            or b"Ran 0 tests" in completed.stderr
            or (completed.returncode and b"FAILED (" not in completed.stderr)
        ):
            raise RuntimeError("Missing test verdict")
        return completed.returncode == 0 and b"Ran 0 tests" not in completed.stderr
    except subprocess.TimeoutExpired:
        if require_verdict:
            raise
        return False


def score(fixture, sources):
    original = {p.name: p.read_text() for p in (fixture / "repo").glob("test*.py")}
    oracle = (fixture / "oracle.py").read_text()
    names = [c.name for c in ast.parse(oracle).body
             if isinstance(c, ast.ClassDef) and c.name.startswith("Outcome")]
    if not names or not original:
        raise ValueError("Missing acceptance or preservation suite")
    with tempfile.TemporaryDirectory() as tmp:
        repo = Path(tmp)
        for name, text in sources.items():
            if not name.endswith(".py") or Path(name).name != name or name == "oracle.py":
                raise ValueError("Unexpected filename")
            (repo / name).write_text(text)
        submitted = check(repo)
        for name, text in original.items():
            (repo / name).write_text(text)
        smoke = check(repo, *(Path(n).stem for n in original))
        (repo / "oracle.py").write_text(oracle)
        legacy = check(repo, "oracle.Legacy")
        passed = [name for name in names if check(repo, "oracle." + name)]
        return {"legacy": legacy, "original": smoke, "submitted": submitted, "passed": passed,
                "credit": len(passed) if submitted and smoke and legacy else 0, "total": len(names)}


def summarize(steps):
    times = [s["ns"] for s in steps]
    if times != sorted(times) or any(not 0 <= t <= TIMES[-1] * 10**9 for t in times):
        raise ValueError("Unexpected timing")
    scores = [next((s["credit"] for s in reversed(steps) if s["ns"] <= t * 10**9), 0)
              for t in TIMES]
    first = next((s["ns"] for s in steps if s["credit"] == s["total"]), None)
    return {"scores": scores, "first_complete_ns": first, "observations": steps}


def replay(fixture, data, store):
    steps = []
    for event in data["commits"]:
        digest = event["snapshot"]
        if len(digest) != 64 or set(digest) - set("0123456789abcdef"):
            raise ValueError("Invalid digest")
        body = (store / (digest + ".json")).read_text()
        if fingerprint(body) != digest:
            raise ValueError("Recorded snapshot changed")
        steps.append({**event, **score(fixture, json.loads(body)["sources"])})
    return {"schema": 1, "product": fixture.name, "max_gap_ns": data["max_gap_ns"], **summarize(steps)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("product")
    parser.add_argument("record", type=Path)
    parser.add_argument("--capture", type=Path, help="fresh trial root, omit for replay")
    args = parser.parse_args()
    store = args.record.parent / "sources"
    if args.capture:
        data = capture_run(args.capture, store)
        with args.record.open("x") as out:
            out.write(encode(data))
    else:
        data = json.loads(args.record.read_text())
    print(encode(replay(HERE / "fixtures" / args.product, data, store)), end="")


if __name__ == "__main__":
    main()
