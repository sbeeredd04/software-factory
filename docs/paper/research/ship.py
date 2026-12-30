"""Reproduce ship.json offline with Python 3.11+ and Git. See ship.md."""

import argparse
from collections import Counter
import hashlib
from itertools import product
import json
from pathlib import Path
import runpy
import subprocess
import sys
import tempfile

from handoff import CLI, HOST, command, commit, factory, require

REPORT = CLI.parents[2] / "factory-ship" / "bin" / "factory-ship-report"
evaluate = runpy.run_path(str(REPORT))["evaluate"]

# Construct inputs independently of the executable. Each column has a known
# allowed prefix. None means the field is absent from the submitted bundle.
# Vary fields within the run and PR separately so one omission isolates one rule.
COLUMNS = {
    "verify_pass": ("run.history", 1, ("pass", "fail", None)),
    "examples_lock": ("verify_lock", 1, ({"ok": True}, {"ok": False}, None)),
    "pr_open": ("pr.state", 1, ("OPEN", "CLOSED", None)),
    "ci_checks": ("checks", 2, ("pass", "skipping", "fail", None)),
    "mergeable": ("pr.mergeable", 1, ("MERGEABLE", "UNKNOWN", None)),
    "review": ("pr.reviewDecision", 2, ("APPROVED", "", "CHANGES_REQUESTED", None)),
    "review_threads": ("review_threads", 1, ([{"isResolved": True}], [{"isResolved": False}], None)),
    "up_to_date": ("behind", 1, (0, 1, None)),
}
TIERS = ("low", "medium", "high", None)


def bundle(values, tier):
    data = {"integration_branch": "dev", "run": {"ticket": "label", "branch": "topic", "phase": "integrate"},
            "revision": {"head": "c" * 40, "tree": "b" * 40},
            "pr": {"number": 1, "headRefOid": "c" * 40, "headRefName": "topic", "baseRefName": "dev", "isDraft": False}}
    if tier is not None:
        data["tier"] = {"tier": tier}
        data["run"]["tier"] = tier
    for (path, _, _), value in zip(COLUMNS.values(), values, strict=True):
        if value is None:
            continue
        if path == "run.history":
            value = [{"event": "verdict", "detail": {"verdict": value, "binding": {"tree": "b" * 40}}}]
        if path == "checks":
            value = [{"name": "suite", "bucket": value}]
        parent, _, key = path.rpartition(".")
        (data[parent] if parent else data)[key] = value
    return data


def matrix():
    totals, counts, tiers = Counter(), Counter(), Counter()
    errors = Counter(verdict=0, blockers=0, requirements=0, missing_fix=0)
    for indices in product(*(range(len(states)) for _, _, states in COLUMNS.values())):
        cells = list(zip(COLUMNS.items(), indices, strict=True))
        expected = {gate for (gate, (_, allowed, _)), i in cells if i >= allowed}
        values = [states[i] for (_, (_, _, states)), i in cells]
        for tier in TIERS:
            result = evaluate(bundle(values, tier))
            verdict = result["verdict"]
            actual = [row["id"] for row in result["blocking"]]
            flags = {row["id"]: row["required"] for row in result["items"]}
            errors["verdict"] += verdict != ("hold" if expected else "ship")
            errors["blockers"] += sorted(actual) != sorted(expected)
            errors["requirements"] += flags != {**dict.fromkeys(COLUMNS, True), "tier": False}
            errors["missing_fix"] += any(not row["fix"] for row in result["blocking"])
            totals[verdict] += 1
            counts[len(actual)] += 1
            if verdict == "ship":
                tiers[tier or "absent"] += 1
    return dict(bundles=sum(totals.values()), decisions=totals, disagreements=errors,
                ships_by_tier=tiers, bundles_by_blocker_count=counts)


def cli_check(data, reporter=REPORT):
    proc = subprocess.run([sys.executable, "-B", str(reporter)], text=True, capture_output=True,
                          input=json.dumps(data), timeout=15)
    require(proc.returncode == 0 and (reporter != REPORT or json.loads(proc.stdout) == evaluate(data)), "report CLI mismatch")
    result = json.loads(proc.stdout)
    return dict(exit=proc.returncode, verdict=result["verdict"], blockers=[i["id"] for i in result["blocking"]])


def boundaries(reporter=REPORT):
    values = [states[0] for _, _, states in COLUMNS.values()]
    good = bundle(values, "low")
    probes = {"all_favourable": good, "no_checks": {**good, "checks": []}}
    for case, path, field in (("run_branch_absent", "run", "branch"), ("pr_head_absent", "pr", "headRefName")):
        data = bundle(values, "low")
        del data[path][field]
        probes[case] = data
    for label, value in (("absent", None), ("null", None), ("empty", ""), ("spaces", "  "),
                         ("embedded_space", "feat/with space"), ("boolean", True), ("integer", 1),
                         ("list", []), ("object", {})):
        for pair in ("source", "target"):
            data = bundle(values, "low")
            fields = ((data["run"], "branch"), (data["pr"], "headRefName")) if pair == "source" else (
                (data, "integration_branch"), (data["pr"], "baseRefName"))
            for group, field in fields:
                if label == "absent":
                    del group[field]
                else:
                    group[field] = value
            probes[f"{pair}_pair_{label}"] = data
    return {key: cli_check(data, reporter) for key, data in probes.items()}


def before():
    """Optional check of the published before column. The ordinary study needs no Git history."""
    revision = "3daaa4ca46cb7cf756c86118224fc3fc4512b5a4"
    root = REPORT.parents[3]
    raw = subprocess.check_output(["git", "show", f"{revision}:{REPORT.relative_to(root)}"], cwd=root)
    require(hashlib.sha256(raw).hexdigest() == "1c4a93140cc726aee2ce0059e602df5971ba1d29c3b8a0feb0c4273c41a1a0dc",
            "unexpected historical reporter")
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / REPORT.name
        path.write_bytes(raw)
        return boundaries(path)


def fast(project):
    command(project, "git", "init", "-q", "-b", "work")
    doc = project / "README.md"
    doc.write_text("Boking guide\n")
    commit(project, "Initial guide")
    factory(project, "setup")
    commit(project, "Set up verification")
    ticket = "guide"
    opened = factory(project, "begin", ticket, "--ask", "Fix the typo in README.md.", "--session", HOST)
    require(opened["lane"] == "fast", "expected fast lane")
    doc.write_text("Booking guide\n")
    commit(project, "Correct the heading")
    checked = factory(project, "verify", ticket, "--session", HOST)
    require(checked["verdict"] == "pass", "documentation change did not pass")
    record = factory(project, "run", "show", ticket)
    lock = subprocess.run([sys.executable, "-B", str(CLI), "--project", str(project), "verify-lock", ticket],
                          cwd=project, capture_output=True, text=True, timeout=15)
    response = json.loads(lock.stdout)
    require(lock.returncode == 1 and response["error"]["code"] == "no_lock", "unexpected lock result")
    data = bundle([states[0] for _, _, states in COLUMNS.values()], record["tier"])
    data["run"], data["verify_lock"] = record, response
    data["pr"]["headRefName"] = record["branch"]
    data["revision"] = json.loads(command(project, "git", "log", "-1", '--format={"head":"%H","tree":"%T"}', "HEAD", "--"))
    data["pr"]["headRefOid"] = data["revision"]["head"]
    integration = factory(project, "config", "get", "run.integration_branch")["value"]
    data["integration_branch"] = data["pr"]["baseRefName"] = integration
    return dict(lane=opened["lane"], phase=record["phase"], verified=checked["verdict"],
                lock_error=response["error"]["code"], report=cli_check(data))


def experiment():
    with tempfile.TemporaryDirectory() as root:
        return dict(schema=1, matrix=matrix(), cli_probes=boundaries(), fast_docs=fast(Path(root).resolve()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--before", action="store_true", help="repeat just the CLI probes on the historical reporter")
    print(json.dumps(before() if parser.parse_args().before else experiment(), indent=2, sort_keys=True))
