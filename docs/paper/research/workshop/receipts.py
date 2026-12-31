"""Compare two local CLI views with and without a synthetic receipt. No jobs run."""
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[4] / "plugins/factory/bin/sstack"
NOW = "2026-01-01T00:00:00Z"
SESSION = "replay"


def history(root, present):
    project = root / "checkout"
    project.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(root), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "GIT_ALLOW_PROTOCOL": "file",
           "GIT_AUTHOR_DATE": NOW, "GIT_COMMITTER_DATE": NOW, "FACTORY_NOW": NOW,
           "CLAUDE_CODE_SESSION_ID": SESSION}

    def run(*args):
        result = subprocess.run(args, cwd=project, env=env, input=b"", capture_output=True, timeout=20)
        if result.returncode or result.stderr:
            raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
        return result.stdout

    def cli(*args):
        return run(sys.executable, "-B", CLI, *args)

    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "replay")
    run("git", "config", "user.email", "replay")
    run("git", "commit", "--allow-empty", "-qm", "Initial workshop")
    cli("setup", "--portable", "--commit")
    cli("begin", "workshop", "--session", SESSION, "--lane", "fast", "--ask",
        "Confirm each workshop job only on its own matching receipt.")
    job = ("run", "job", "workshop", "--session", SESSION, "--job")
    for name in ("first", "second"):
        assert json.loads(cli(*job, name, "--state", "started"))["recorded"] is True
    finish = ("--state", "finished", "--exit-code", "0")
    assert json.loads(cli(*job, "second", *finish))["recorded"] is True

    # The fixture supplies one independent record, either now or after the hold.
    receipt = root / "first.json"
    expected = {"schema": 1, "ticket": "workshop", "job": "first", "exit_code": 0,
                "revision": run("git", "rev-parse", "HEAD").decode().strip()}

    def deliver():
        with receipt.open("x") as out:
            out.write(json.dumps(expected, indent=2, sort_keys=True) + "\n")

    def decision():
        if receipt.is_file() and json.loads(receipt.read_bytes()) == expected:
            return "confirm"
        return "hold"

    if present:
        deliver()
    views = {"assignment": cli("assignment", "workshop", "--session", SESSION),
             "status_work": cli("status", "--work", "--session", SESSION)}
    assignment = json.loads(views["assignment"])
    row, = json.loads(views["status_work"])["runs"]
    second = {"job": "second", "state": "finished", "exit_code": 0}
    assert assignment["execution"] == "owned" and row["ticket"] == "workshop"
    assert assignment["run"]["jobs"] == {"active": ["first"], "latest": second}
    assert row["jobs"] == {"started_without_exit": ["first"], "latest_exit": second}

    show = ("run", "show", "workshop")
    before = cli(*show)
    decisions = [decision()]
    if not present:
        assert decisions == ["hold"] and cli(*show) == before
        deliver()
        decisions.append(decision())
    assert decisions[-1] == "confirm"
    report = (*job, "first", *finish)
    recorded = [json.loads(cli(*report))["recorded"]]
    after = cli(*show)
    baseline = json.loads(before)
    event = json.loads(after)["history"][-1]
    assert event["event"] == "job" and event["detail"] == {**second, "job": "first"}
    assert json.loads(after) == {**baseline, "history": [*baseline["history"], event]}
    recorded.append(json.loads(cli(*report))["recorded"])
    unchanged = cli(*show) == after
    assert recorded == [True, False] and unchanged
    return views, {"decisions": decisions, "recorded": recorded, "duplicate_unchanged": unchanged}


if __name__ == "__main__":
    if len(sys.argv) != 1 or not __debug__:
        raise SystemExit("Run python3 -IB receipts.py without arguments or optimization.")
    with tempfile.TemporaryDirectory() as folder:
        left, present = history(Path(folder), True)
    with tempfile.TemporaryDirectory() as folder:
        right, missing = history(Path(folder), False)
    identical = {name: left[name] == right[name] for name in left}
    assert all(identical.values())
    print(json.dumps({"schema": 1, "identical": identical, "present": present, "missing": missing},
                     indent=2, sort_keys=True))
