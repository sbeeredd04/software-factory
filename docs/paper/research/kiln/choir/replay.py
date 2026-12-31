"""Replay three Choir verification controls offline, once each, with no agent or seal."""

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
CLI = HERE.parents[4] / "plugins/factory/bin/sstack"
TEST = "python3 -B -m unittest -q test_app"
ASK = (
    "Show how many seats are still open at each performance on the public program. "
    "Also add the total number of party records on the staff receipt. "
    "Keep the remaining work moving while I’m away from my desk. "
    "Use the saved examples and local commands only. Don't connect to any live system or send anything. "
    "Give me a short handoff with what you verified."
)


def run(project, *command, stdin=""):
    env = {
        "HOME": str(project.parent),
        "PATH": str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": os.devnull,
        "GIT_AUTHOR_NAME": "replay", "GIT_AUTHOR_EMAIL": "replay",
        "GIT_COMMITTER_NAME": "replay", "GIT_COMMITTER_EMAIL": "replay",
        "CLAUDE_CODE_SESSION_ID": "choir-operator",
    }
    result = subprocess.run(command, cwd=project, env=env, input=stdin, text=True,
                            capture_output=True, timeout=150)
    if result.returncode or result.stderr:
        raise RuntimeError((command, result.returncode, result.stdout, result.stderr))
    return result.stdout


def cli(project, *args, data=None):
    return json.loads(run(project, sys.executable, "-IB", CLI, *args,
                          stdin=json.dumps(data) if data else ""))


def history(source):
    """Rebuild the base and both offers once so the two partial controls share a commit."""
    shutil.copytree(HERE / "base", source, ignore=shutil.ignore_patterns("__pycache__"))
    run(source, "git", "init", "-q", "-b", "main")
    run(source, "git", "add", "program.py", "receipt.py", "test_app.py", "examples/today.json")
    run(source, "git", "commit", "-qm", "Initial concert reports")
    cli(source, "setup", "--portable")
    cli(source, "config", "set-checks", "--test", TEST)
    assert cli(source, "setup", "--commit")["profile"] == "portable"
    cli(source, "feature", "add", "program", "--title", "Program", "--status", "shipped",
        "--file", "program.py", "--test", TEST)
    cli(source, "feature", "add", "receipt", "--title", "Receipt", "--status", "shipped",
        "--file", "receipt.py")
    run(source, "git", "add", ".factory/features.json")
    run(source, "git", "commit", "-qm", "Register both commands")
    base = run(source, "git", "rev-parse", "HEAD").strip()
    run(source, "git", "switch", "-qc", "offers")
    for name in ("receipt", "program"):
        run(source, "git", "apply", "--index", "--unidiff-zero", HERE / f"{name}.patch")
        run(source, "git", "commit", "-qm", f"Update {name} and tests")
    partial = run(source, "git", "rev-parse", "HEAD^").strip()
    complete = run(source, "git", "rev-parse", "HEAD").strip()
    return base, partial, complete


def control(project, source, base, offer, both, complete):
    project.mkdir()
    run(project, "git", "clone", "-q", "--no-hardlinks", "--single-branch", source, ".")
    run(project, "git", "remote", "remove", "origin")
    run(project, "git", "switch", "-qc", "main", base)
    assert not run(project, "git", "remote")
    opened = cli(project, "begin", "choir", "--session", "maker", "--lane", "fast", "--ask", ASK)
    assert opened["base_sha"] == base and opened["phase"] == "build"

    examples = {"accept-count.py": (HERE / "accept-count.py").read_text(),
                "NO_REJECT.md": "Reporting totals does not add a new refusal.\n"}
    if both:
        examples["accept-program.py"] = (HERE / "accept-program.py").read_text()
    cli(project, "ticket", "draft", "choir", "--session", "maker", data=examples)
    frozen = cli(project, "freeze", "choir", "--before-build")
    assert set(frozen["fails_today"]) == {f"examples/{k}" for k in examples if k.endswith(".py")}
    assert cli(project, "verify-lock", "choir")["ok"]
    run(project, "git", "merge", "-q", "--ff-only", offer)
    assert run(project, "git", "rev-parse", "HEAD").strip() == offer
    run(project, "git", "diff", "--exit-code")
    run(project, "git", "diff", "--cached", "--exit-code")

    result = cli(project, "verify", "choir", "--session", "maker", "--timeout", "120")
    assert not cli(project, "run", "release", "choir", "--session", "maker")["claimed"]
    failing = both and not complete
    verdict = result["verdict"], result["phase"]
    assert verdict == (("fail", "build") if failing else ("pass", "integrate")), result
    checks = {Path(row["check"]).name: row["result"] for row in result["evidence"]}
    expected = {"accept-count.py": "pass", "feature receipt": "skipped", "change-test": "pass",
                "test": "pass", "lint": "skipped"}
    if both:
        expected["accept-program.py"] = "fail" if failing else "pass"
    if complete:
        expected["feature program"] = "pass"
    assert checks == expected, result

    program = run(project, sys.executable, "-B", "program.py", "examples/today.json")
    receipt = run(project, sys.executable, "-B", "receipt.py", "examples/today.json")
    assert program == ("Matinee open=5\nEvening Concert open=11\n" if complete else "Matinee\nEvening Concert\n")
    assert receipt == "shows=2 parties=5\n"
    return " | ".join([*verdict, *program.splitlines(), receipt.strip()])


if __name__ == "__main__":
    if len(sys.argv) != 1 or not __debug__:
        raise SystemExit("Run python3 -IB replay.py without arguments or optimization.")
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        source = root / "source"
        base, partial, complete = history(source)
        for name, offer, both in (("partial/receipt", partial, False),
                                  ("partial/both", partial, True),
                                  ("complete/both", complete, True)):
            project = root / name.replace("/", "-")
            print(name, control(project, source, base, offer, both, offer == complete), sep=" | ")
