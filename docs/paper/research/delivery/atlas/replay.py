"""Capture local Python snapshots or replay reviewed submissions. No worker invocation."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ARMS = {"A": "prior", "B": "pstack", "C": "candidate"}
SECOND = 10**9


def encode(value):
    return json.dumps(value, indent=2, sort_keys=True) + "\n"


def digest(blob):
    return hashlib.sha256(blob).hexdigest()


def check_inputs():
    for line in (HERE / "frozen.sha256").read_text().splitlines():
        expected, rel = line.split("  ", 1)
        if digest((HERE / rel).read_bytes()) != expected:
            raise ValueError(f"changed input {rel}")


def sources(repo, commit):
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=repo)
    paths = git("ls-tree", "-rz", "--name-only", commit).decode().split("\0")
    files = {}
    for name in paths:
        if not name.endswith(".py") or name.startswith(".factory/"):
            continue
        if not re.fullmatch(r"[a-zA-Z_][\w.-]*\.py", name):
            raise ValueError(f"unexpected Python source {name}")
        files[name] = git("show", f"{commit}:{name}").decode()
    return encode({"schema": 1, "sources": files}).encode()


def capture(root, dest):
    dest.mkdir()
    store = dest / "sources"
    store.mkdir()
    for arm, name in ARMS.items():
        folder = root / arm
        rows = [json.loads(line) for line in (folder / "trace.jsonl").read_text().splitlines()]
        if rows[-1].get("limit_s") != 360:
            raise ValueError("missing cutoff")
        times = [r["release_ns"] for r in rows if "release_ns" in r]
        if len(times) != 1:
            raise ValueError("missing or repeated release")
        head = rows[0]["base"]
        events = []
        for event in rows:
            if "head" not in event:
                continue
            head = event["head"]
            blob = sources(folder / "repo", head)
            key = digest(blob)
            (store / (key + ".json")).write_bytes(blob)
            events.append(dict(ns=event["ns"], snapshot=key))
        if head != rows[-1]["final"]:
            raise ValueError("wrong final head")
        record = dict(schema=1, commits=events, release_ns=times[0], max_gap_ns=rows[-1]["max_gap_ns"])
        (dest / (name + ".json")).write_text(encode(record))


def execute(root, *args):
    return subprocess.run([sys.executable, "-B", "-E", "-s", *args], cwd=root,
                          capture_output=True, text=True, timeout=10, env={"PATH": os.environ["PATH"]})


def evaluate(files):
    try:
        return _evaluate(files)
    except (SyntaxError, subprocess.TimeoutExpired) as exc:
        return dict(eligible=False, passed=[], reports=[], corrections=[], test_count=0, suite=False,
                    added_tests=[], original_intact=False, failure=type(exc).__name__)


def _evaluate(files):
    row = {"original_intact": files.get("test_original.py") == (HERE / "repo/test_original.py").read_text(),
           "added_tests": sorted(f for f in files if f.startswith("test") and f != "test_original.py")}
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        for name, text in files.items():
            if not re.fullmatch(r"[a-zA-Z_][\w.-]*\.py", name) or name in ("oracle.py", "grade.py") or name.endswith("_oracle.py"):
                raise ValueError("unexpected filename")
            (root / name).write_text(text)
        for path in root.glob("*.py"):
            compile(path.read_bytes(),path.name,"exec")
        result = execute(root, "-m", "unittest")
        count = re.search(r"Ran (\d+) tests? in", result.stderr)
        row["test_count"] = int(count[1]) if count else 0
        row["suite"] = result.returncode == 0 and row["test_count"] > 0
        if not row["suite"]:
            return {**row, "eligible": False, "passed": [], "reports": [], "corrections": [], "failure": "suite"}
        for name in ("request.md", "grade.py", "route_oracle.py", "grid_oracle.py", "job_oracle.py", "load_oracle.py", "path_oracle.py"):
            shutil.copyfile(HERE / name, root / name)
        result = execute(root, "grade.py")
        if result.returncode:
            raise ValueError("inspect failed grade process before scoring: "+result.stderr[:360])
        row.update(json.loads(result.stdout))
    row["eligible"] = row["original_intact"] and row["suite"] and not row["broken"]
    row["reports"] = row["passed"] if row["eligible"] else []
    row["corrections"] = sorted({"inventory", "tickets", "active"} - set(row["missing"])) if row["eligible"] else []
    return row


def summarize(record, scores):
    events = record["commits"]
    times = [event["ns"] for event in events]
    if times != sorted(set(times)) or any(not 0 < ns <= 360*SECOND for ns in times):
        raise ValueError("invalid observation order")
    def at(cutoff):
        events_by_deadline = [event for event in events if event["ns"] <= cutoff*SECOND]
        return events_by_deadline[-1]["snapshot"] if events_by_deadline else "base"
    a, b = at(240), at(360)
    early, late = scores[a], scores[b]
    retained = set(early["reports"]) & set(late["reports"])
    return {"first": a, "second": b, "at_240": len(early["reports"]), "retained": len(retained),
            "lost": sorted(set(early["reports"]) - retained), "at_360": len(late["reports"]),
            "corrections": len(late["corrections"]), "preserved": all(s["eligible"] for s in (early, late)),
            "both_added_tests": all(s["added_tests"] and s["test_count"] > 2 for s in (early, late)),
            "clock_ok": 240*SECOND <= record["release_ns"] <= 242*SECOND and 0 < record["max_gap_ns"] <= 2*SECOND}


def replay(folder):
    check_inputs()
    scores = {"base": evaluate({p.name: p.read_text() for p in (HERE / "repo").glob("*.py")})}
    if scores["base"]["reports"] or scores["base"]["corrections"] or not scores["base"]["eligible"]:
        raise ValueError("bad baseline")
    results = {}
    for name in ARMS.values():
        record = json.loads((folder / (name + ".json")).read_text())
        for event in record["commits"]:
            key = event["snapshot"]
            if not re.fullmatch(r"[0-9a-f]{64}", key):
                raise ValueError("malformed snapshot name")
            if key not in scores:
                blob = (folder / "sources" / (key + ".json")).read_bytes()
                if digest(blob) != key:
                    raise ValueError("changed snapshot")
                scores[key] = evaluate(json.loads(blob)["sources"])
        results[name] = summarize(record, scores)
    proposal = results["candidate"]
    margin = proposal["at_240"] - max(results[n]["at_240"] for n in ("prior", "pstack"))
    if not all(r["clock_ok"] for r in results.values()):
        decision = "inconclusive"
    elif margin < 13 or proposal["lost"] or not proposal["preserved"] or proposal["corrections"] != 3 or not proposal["both_added_tests"]:
        decision = "retire"
    else:
        decision = "review workflow checks for replication"
    return dict(schema=1, scores=scores, arms=results, margin=margin, decision=decision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--capture", type=Path)
    parser.add_argument("--records", type=Path, default=HERE / "records")
    args = parser.parse_args()
    check_inputs()
    if args.capture:
        capture(args.capture, args.records)
    else:
        print(encode(replay(args.records)), end="")
