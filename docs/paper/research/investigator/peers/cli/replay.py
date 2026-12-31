"""Replay the focused peer holdout with two trusted checkout roots."""
import argparse
import hashlib
import json
import os
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory

INPUT = "28aeedf0ed4926360533f3b04f45006c53af3017a4f1094ba39dddf842889bcc"
OUTPUTS = ("55ce72071b76b7e3192c16774ec5d5736d31ed2caaf82c261bf46737f84eddc2",
           "261ccfc7a9a1bed17c919e8d81c0a23a6b8e99e7de0bd631ac7b173d412fcdb0")
FIELDS = ("failed_tickets", "later_pass", "still_failing", "unknown", "pass_only")


def require(ok, context):
    if not ok:
        raise ValueError(context)


def inputs():
    data = json.loads(Path(__file__).with_name("cases.json").read_bytes())
    commands = data.pop("commands")
    for tickets in data["projects"].values():
        for history in tickets.values():
            for i, (result, *checks) in enumerate(history):
                history[i] = []
                for check in checks:
                    label, code = check.split(":")
                    row = dict(check=label, result=result, detail="diagnostic_zebra")
                    if code != "-":
                        row["command"] = commands[code]
                    history[i].append(row)
    canonical = json.dumps(data, sort_keys=True, indent=2) + "\n"
    require(hashlib.sha256(canonical.encode()).hexdigest() == INPUT, "holdout inputs changed")
    return data["projects"], data["cases"]


def invoke(project, *args):
    process = subprocess.run(args, cwd=project, input=b"", capture_output=True, timeout=25)
    require(not process.returncode and not process.stderr, (project.name, args[0], process.returncode))
    return process.stdout


def cli(project, root, name, *args):
    entry = root / "plugins/factory/bin" / name
    return invoke(project, sys.executable, "-B", entry, "--project", project, *args)


def prepare(project, root, tickets):
    project.mkdir()
    invoke(project, "git", "init", "-q", "-b", "main")
    (project / "README.md").write_text(f"# {project.name}\n")
    invoke(project, "git", "add", "README.md")
    invoke(project, "git", "-c", "user.name=Fixture", "-c", "user.email=test@fixture.invalid",
           "commit", "-qm", "fixture")
    rev = invoke(project, "git", "rev-parse", "HEAD").decode().strip()
    path = project.with_suffix(".json")
    for ticket, history in tickets.items():
        def run(action, *args):
            session = [] if action == "create" else ["--session", "writer"]
            cli(project, root, "factory", "run", action, ticket, *args, *session)

        run("create", "--branch", "feat/" + ticket, "--base-sha", rev)
        run("claim")
        run("advance", "plan")
        run("advance", "build")
        for event in history:
            path.write_text(json.dumps(event))
            run("advance", "verify")
            run("verdict", "--verdict", event[0]["result"], "--evidence-file", path)
        run("release")
        record = json.loads((project / ".factory/runs" / (ticket + ".json")).read_bytes())
        saved = [r["detail"]["evidence"] for r in record["history"] if r["event"] == "verdict"]
        require(saved == history, ticket)


def snapshot(project):
    return {p: (p.stat().st_mode, p.stat().st_mtime_ns, p.stat().st_size,
                p.read_bytes() if p.is_file() else None)
            for p in project.rglob("*") if ".git" not in p.relative_to(project).parts}


def inspect(project, root, tickets, outputs, mode, *args):
    before = snapshot(project)
    for name in (["sstack"] if "--ticket" not in args else ["sstack", "factory"]):
        raw = cli(project, root, name, "improve", *args)
        key = f"{project.name}.{mode}.{name}"
        require(snapshot(project) == before, f"state changed at {key}")
        require(not any(s in raw for s in (b"pytest", b"private_fixture", b"diagnostic_zebra")), key)
        outputs[key] = raw
        require(raw == outputs[f"{project.name}.{mode}.sstack"], f"aliases disagree at {key}")
    report = json.loads(raw)
    require(report["read_only"] and report["runs_examined"] == len(tickets), key)
    require(len(report["recommendations"]) <= 3, key)
    for row in report["recommendations"]:
        def commands(ticket, result):
            history = tickets[ticket] if result == "fail" else tickets[ticket][-1:]
            return {r.get("command") for event in history for r in event
                    if r["check"] == row["check"] and r["result"] == result}

        evidence = row["evidence"]
        left, right = evidence["examples"]
        a, b = commands(left, "fail"), commands(right, "fail")
        require(left != right and a and b, key)
        control = evidence["comparison"]
        if control is not None:
            passed = commands(control, "pass")
            require(not commands(control, "fail") and a | b <= passed, key)
            require(None not in a | b or passed == {None}, key)
    return report


def score(case, report, unchanged):
    focus = case["focus"]
    rows = report["recommendations"]
    require(report["repeated_check_count"] == case["scope"], focus)
    ordered = [r["check"] for r in rows] == case["order"]
    hits = 0
    for row in rows:
        label, e = row["check"], row["evidence"]
        require(e["examples"][0] == focus, focus)
        if label not in case["leads"]:
            continue
        require([e[k] for k in FIELDS] == case["counts"][label], focus)
        if case["bucket"] == "advisory" and unchanged:
            continue
        peer, expected = case["leads"][label]
        if expected == "existing":
            require(e["comparison"] is not None, focus)
            continue
        peers = peer if isinstance(peer, list) else [peer]
        matched = e["comparison"] == expected and (peer is None or e["examples"][1] in peers)
        ordered &= matched
        hits += int(matched and expected is not None)
    return ordered, hits


def replay(folder, roots):
    projects, cases = inputs()
    with ThreadPoolExecutor(max_workers=3) as pool:
        tasks = [pool.submit(prepare, folder / p, roots[0], t) for p, t in projects.items()]
        for task in tasks:
            task.result()
    baseline = {}
    for arm, root in enumerate(roots):
        outputs = {} if arm else baseline
        for p, tickets in projects.items():
            inspect(folder / p, root, tickets, outputs, "full")
            inspect(folder / p, root, tickets, outputs, "brief", "--brief")
        require(all(baseline[k] == v for k, v in outputs.items()), "unfocused output changed")
        discovered = hits = protected = advisory_changes = 0
        for case in cases:
            p, focus = case["project"], case["focus"]
            report = inspect(folder / p, root, projects[p], outputs, focus, "--brief", "--ticket", focus)
            key = f"{p}.{focus}.sstack"
            same = outputs[key] == baseline[key]
            ok, n = score(case, report, same)
            if case["bucket"] == "discovery":
                discovered += ok
                hits += n
            elif case["bucket"] == "protected":
                require(same and ok, key)
                protected += 1
            else:
                require(ok, key)
                advisory_changes += not same
        digest = hashlib.sha256(b"".join(outputs[k] for k in sorted(outputs))).hexdigest()
        print(("baseline", "candidate")[arm], dict(scenarios=discovered, comparisons=hits,
              protected=protected, advisory_changes=advisory_changes, commands=len(outputs), sha256=digest))
        require((discovered, hits, protected) == (7 * arm, 8 * arm, 19), "scores differ")
        require(digest == OUTPUTS[arm], "output bytes differ from the recorded study")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("baseline", type=Path)
    parser.add_argument("candidate", type=Path)
    args = parser.parse_args()
    with TemporaryDirectory() as directory:
        for key in ("CLAUDE_PROJECT_DIR", "FACTORY_UNATTENDED", "CLAUDE_CODE_SESSION_ID"):
            os.environ.pop(key, None)
        os.environ.update(GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull, TMPDIR=directory,
                          FACTORY_NOW="2026-09-12T11:00:00Z", PYTHONDONTWRITEBYTECODE="1")
        replay(Path(directory).resolve(), (args.baseline.resolve(), args.candidate.resolve()))
