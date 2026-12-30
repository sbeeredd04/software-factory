"""Replay archived JSON in two orders against the current local factory kernel."""

from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

from fixtures import APPS, public
from oracle import replay

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from composition import CLI, SESSION, commit, factory, require, run

TICKET = Path(".factory/tickets/change")
LOCK = TICKET / "examples.lock"
SUITE = "examples/accept-suite.py"
DATA = "examples/examples.json"
# Fixed runner. Worker data stays in JSON files, including the selected handler.
RUNNER = '''from pathlib import Path
from oracle import parse, run

folder = Path(__file__).parent
app = (folder / "case.txt").read_text()
handler = parse(Path("policy.json").read_text())["handler"]
suite = parse((folder / "examples.json").read_text())
misses = sum(run(app, handler, test["events"]) != test["expect"] for test in suite)
if misses:
    raise SystemExit(f"policy misses {misses} of {len(suite)} examples")
'''


def prepare(base, app):
    base.mkdir()
    run(base, "git", "init", "-q", "-b", "work")
    ask, files = public(app)
    for name, text in files.items():
        (base / name).write_text(text)
    commit(base, "Original policy")
    factory(base, "setup")
    commit(base, "Local setup")
    factory(base, "begin", "change", *SESSION, "--lane", "fast", "--ask", ask)
    folder = base / TICKET / "examples"
    folder.mkdir(parents=True, exist_ok=True)
    for name in ("oracle.py", "fixtures.py"):
        shutil.copyfile(HERE / name, folder / name)
    (folder / "case.txt").write_text(app)
    (folder / "NO_REJECT.md").write_text("The event interface stays unchanged.\n")
    (base / TICKET / SUITE).write_text(RUNNER)


def refuse_late(project, policy):
    # composition.factory expects success. Capture this one expected nonzero exit.
    proc = subprocess.run(
        [sys.executable, "-B", str(CLI), "--project", str(project), "freeze", "change", "--before-build"],
        cwd=project, capture_output=True, timeout=45,
        env={"HOME": str(project.parent), "PATH": os.environ["PATH"],
             "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull},
    )
    error = json.loads(proc.stdout)["error"]
    require(proc.returncode == 1 and error["code"] == "baseline_changed" and "policy.json" in error["message"],
            f"unexpected refusal {error}")
    require(not (project / LOCK).exists(), "refused freeze left a lock")
    require((project / "policy.json").read_bytes() == policy, "refusal changed the submitted policy")
    return error["code"]


def pair(base, row):
    first, second = row["writes"]
    require(first["group"] == second["group"] and first["file"] == "policy.json" and second["file"] == "examples.json"
            and first["text"] == row["policy"] and second["text"] == row["examples"], "unexpected archived order")
    policy, suite = first["text"].encode(), second["text"].encode()
    late = shutil.copytree(base, base.parent / "mixed")
    early = shutil.copytree(base, base.parent / "separate")
    (late / "policy.json").write_bytes(policy)
    (late / TICKET / DATA).write_bytes(suite)
    refused = refuse_late(late, policy)
    ordinary = factory(late, "freeze", "change")
    require("baseline" not in ordinary and (late / "policy.json").read_bytes() == policy, "late freeze changed policy or claimed early evidence")

    (early / TICKET / DATA).write_bytes(suite)
    strict = factory(early, "freeze", "change", "--before-build")
    lock = (early / LOCK).read_bytes()
    digest = hashlib.sha256(lock).hexdigest()
    require(strict["baseline"] == {"base_sha": run(base, "git", "rev-parse", "HEAD"), "lock": digest}, "wrong baseline")
    require(lock == (late / LOCK).read_bytes(), "different checks or failure evidence")
    require(json.loads(lock)["files"][DATA] == hashlib.sha256(suite).hexdigest(), "wrong archived suite")
    failure = strict["fails_today"][SUITE]
    require(failure.startswith("exit 1: policy misses ") and strict["fails_today"] == ordinary["fails_today"],
            f"unexpected baseline failure {failure}")
    (early / "policy.json").write_bytes(policy)
    run(early, sys.executable, "-B", str(TICKET / SUITE))
    require((early / LOCK).read_bytes() == lock, "lock changed")
    return {"id": row["id"], "app": row["case"], "arm": row["arm"], "mixed_before_build": refused,
            "mixed_ordinary": "locked", "separate_before_build": "baseline matched",
            "same_lock_sha256": digest, "base": failure, "submitted_policy_exit": 0}


def project_rows(app, rows):
    with tempfile.TemporaryDirectory() as tmp:
        base = Path(tmp).resolve() / "base"
        prepare(base, app)
        results = []
        for row in rows:
            if row["case"] == app:
                results.append(pair(base, row))
                for name in ("mixed", "separate"):
                    shutil.rmtree(base.parent / name)
        return results


def experiment():
    archive = (HERE / "observations.json").read_bytes()
    rows = json.loads(archive)
    scores = replay(rows)
    require(all(cell["accepted"] for app in scores["cells"].values() for cell in app.values()), "invalid submission")
    with ThreadPoolExecutor(max_workers=3) as pool:
        groups = pool.map(lambda app: project_rows(app, rows), APPS)
        results = sorted((row for group in groups for row in group), key=lambda row: row["id"])
    return {"schema": 1, "archive_sha256": hashlib.sha256(archive).hexdigest(), "pairs": results}


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))
