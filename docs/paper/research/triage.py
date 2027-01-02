"""Read-only triage on seven prefixes of one project. See triage.md for the design."""
from __future__ import annotations

import argparse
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


def replay_size(raw):
    """Reconstruct only the original history format on a separate copy of the output."""
    def encode(doc):
        return (json.dumps(doc, sort_keys=True, indent=2, ensure_ascii=False) + "\n").encode("utf-8")

    doc = json.loads(raw)
    require(encode(doc) == raw, "run output formatting changed")
    for run in doc.get("runs", [doc]):
        # This fixture never lists a decision before its first verdict.
        first = next(i for i, event in enumerate(run["history"]) if event["event"] == "verdict")
        boundary = run.pop("numbered_from")
        require(type(boundary) is int and boundary == first, "unexpected decision numbering boundary")
        for event in run["history"]:
            if event["event"] == "verdict" and event["detail"]["verdict"] == "pass":
                checks = event["detail"]["binding"].pop("checks")
                require(set(checks) == {"paths", "digest"} and checks["paths"] == []
                        and len(checks["digest"]) == 64, "unexpected checks in synthetic project")
    return len(encode(doc))


def read(project, *args, current=False):
    env = dict(PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
               HOME=str(project.parent), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               FACTORY_NOW=NOW, PYTHONIOENCODING="utf-8")
    result = subprocess.run([sys.executable, "-B", str(CLI.with_name("sstack")), "--project", str(project), *args],
                            cwd=project, env=env, capture_output=True, check=True, timeout=45)
    raw = result.stdout
    size = replay_size(raw) if args[0] == "run" and not current else len(raw)
    return json.loads(raw), size


def observe(project, name, current):
    runs, full_size = read(project, "run", "list", current=current)
    regular, regular_size = read(project, "improve")
    brief, brief_size = read(project, "improve", "--brief")
    histories = {run["ticket"]: run for run in runs["runs"]}
    require(len(histories) == brief["runs_examined"] == regular["runs_examined"], "run count changed")
    leads = {row["check"]: row["evidence"] for row in brief["recommendations"]}
    selected = {ticket for e in leads.values() for ticket in e["examples"] + [e["comparison"]] if ticket}
    opened = 0
    for ticket in sorted(selected):
        run, size = read(project, "run", "show", ticket, current=current)
        require(run == histories[ticket], "selected record differs from list")
        opened += size
    return {
        "checkpoint": name, "tickets": len(histories), "repeats": brief["repeated_check_count"],
        "leads": leads, "opened": sorted(selected),
        "bytes": {"run_list": full_size, "improve": regular_size, "brief": brief_size,
                  "brief_and_opened": brief_size + opened},
    }


def experiment(current=False):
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
            results.append(observe(project, name, current))
    return {"schema": 1, "checkpoints": results}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--current", action="store_true", help="measure emitted bytes with current check bindings")
    print(json.dumps(experiment(parser.parse_args().current), sort_keys=True, indent=2))
