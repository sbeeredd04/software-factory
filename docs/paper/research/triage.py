"""Read-only triage on seven prefixes of one project. See triage.md for the design."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from handoff import CLI, NOW, command, commit, factory, require

PRIMARY = "feature export"
SECONDARY = ("archive", "ledger", "receipt")
# Each (verdict, check names) pair denotes one observation. Individual rows in
# these synthetic bundles agree with the run, but a later run may omit a check.
FAIL = ("fail", (PRIMARY,))
PASS = ("pass", (PRIMARY,))
PAIR = (("fail", SECONDARY), ("pass", SECONDARY))
CHECKPOINTS = (
    ("empty", ()),
    ("retry", (("a", (FAIL, FAIL)),)),
    ("recovery", (("b", (FAIL, PASS)),)),
    ("comparison", (("c", (PASS,)),)),
    ("omitted", (("d", (FAIL, ("pass", ("lint",)))),)),
    ("missing", (("e", (FAIL,)),)),
    ("crowded", (("f", PAIR), ("g", PAIR))),
)


def record(project, base, ticket, observations):
    evidence = project.parent / "observations.json"

    def run(action, *args):
        return factory(project, "run", action, ticket, *args, "--session", "worker")

    factory(project, "run", "create", ticket, "--branch", "feat/" + ticket, "--base-sha", base)
    run("claim")
    for phase in ("plan", "build"):
        run("advance", phase)
    for verdict, labels in observations:
        rows = [{"check": name, "result": verdict} for name in labels]
        evidence.write_text(json.dumps(rows) + "\n", encoding="utf-8")
        run("advance", "verify")
        run("verdict", "--verdict", verdict, "--evidence-file", str(evidence))
    run("release")


def read(project, *args):
    # Use the emitted bytes, including formatting. Echo no raw records to the reader.
    env = dict(PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
               HOME=str(project.parent), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               FACTORY_NOW=NOW, PYTHONIOENCODING="utf-8")
    result = subprocess.run([sys.executable, "-B", str(CLI.with_name("sstack")), "--project", str(project), *args],
                            cwd=project, env=env, capture_output=True, check=True, timeout=45)
    return json.loads(result.stdout.decode("utf-8")), len(result.stdout)


def observe(project, name):
    runs, full_size = read(project, "run", "list")
    regular, regular_size = read(project, "improve")
    brief, brief_size = read(project, "improve", "--brief")
    histories = {run["ticket"]: run for run in runs["runs"]}
    require(len(histories) == brief["runs_examined"] == regular["runs_examined"], "run count changed")
    leads = {row["check"]: row["evidence"] for row in brief["recommendations"]}
    selected = {ticket for e in leads.values() for ticket in e["examples"] + [e["comparison"]] if ticket}
    opened = 0
    for ticket in sorted(selected):
        run, size = read(project, "run", "show", ticket)
        require(run == histories[ticket], "selected record differs from list")
        opened += size
    return {
        "checkpoint": name, "tickets": len(histories), "repeats": brief["repeated_check_count"],
        "leads": leads, "opened": sorted(selected),
        "bytes": {"run_list": full_size, "improve": regular_size, "brief": brief_size,
                  "brief_and_opened": brief_size + opened},
    }


def experiment():
    results = []
    with tempfile.TemporaryDirectory() as temp:
        project = Path(temp).resolve() / "project"
        project.mkdir()
        command(project, "git", "init", "-q", "-b", "work", "--object-format=sha1")
        (project / "README.md").write_text("Report export\n", encoding="utf-8")
        commit(project, "Initial report")
        base = command(project, "git", "rev-parse", "HEAD")
        for name, additions in CHECKPOINTS:
            for ticket, observations in additions:
                record(project, base, ticket, observations)
            results.append(observe(project, name))
    return {"schema": 1, "checkpoints": results}


if __name__ == "__main__":
    print(json.dumps(experiment(), sort_keys=True, indent=2))
