"""A synthetic interaction between two disjoint edits, checked by the real factory CLI.

    python3 -B docs/paper/research/composition.py > docs/paper/research/composition.json

Requires Python 3.11+ and Git. All checkouts are temporary copies of one base.
The narrow and lifecycle examples are frozen in separate copies before A is
built. B is the same edit alone and after A. This exercises local verification,
including replay of a completed ticket. No release or remote merge is made.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[3] / "plugins" / "factory" / "bin" / "factory"
SESSION = ("--session", "fixture")
BOOK = """def book(amount):
    return {"amount": amount, "paid": False, "status": "pending"}
"""
FREE = BOOK.replace('"pending"', '"confirmed" if amount == 0 else "pending"')
KEEP = """def cleanup(booking, stale):
    return booking
"""
EXPIRE = """def cleanup(booking, stale):
    if stale and not booking["paid"]:
        return dict(booking, status="cancelled")
    return booking
"""
FIXED = EXPIRE.replace("if stale", 'if stale and booking["status"] == "pending"')
IMPORTS = """import sys
sys.path.insert(0, ".")
from booking import book
from cleanup import cleanup
"""
NARROW = """free = book(0)
assert free["status"] == "confirmed" and not free["paid"]
"""
LIFECYCLE = NARROW + 'assert cleanup(free, stale=True)["status"] == "confirmed"\n'
ORDINARY = """due = book(10)
assert cleanup(due, stale=True)["status"] == "cancelled"
assert cleanup(due, stale=False) == due
paid = dict(due, paid=True, status="confirmed")
assert cleanup(paid, stale=True) == paid
"""


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def run(project: Path, *args: str) -> str:
    env = dict(PATH=str(Path(sys.executable).parent) + os.pathsep + os.environ["PATH"],
               HOME=str(project.parent), GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
               GIT_AUTHOR_NAME="fixture", GIT_COMMITTER_NAME="fixture",
               GIT_AUTHOR_EMAIL="fixture", GIT_COMMITTER_EMAIL="fixture", PYTHONDONTWRITEBYTECODE="1")
    proc = subprocess.run(args, cwd=project, env=env, capture_output=True, text=True, timeout=45)
    require(proc.returncode == 0, f"{Path(args[0]).name} failed: {proc.stdout[-300:]} {proc.stderr[-300:]}")
    return proc.stdout.strip()


def factory(project: Path, *args: str) -> dict:
    return json.loads(run(project, sys.executable, "-B", str(CLI), "--project", str(project), *args))


def commit(project: Path, message: str) -> None:
    run(project, "git", "add", "-A")
    run(project, "git", "commit", "-qm", message)


def intake(project: Path, ticket: str, example: str) -> None:
    factory(project, "begin", ticket, *SESSION, "--lane", "fast", "--ask", ticket)
    # Ticket intake supplies the example. Only the CLI writes locks and run state.
    folder = project / ".factory" / "tickets" / ticket / "examples"
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "accept-case.py").write_text(IMPORTS + example, encoding="utf-8")
    (folder / "NO_REJECT.md").write_text("Only valid bookings are in scope.\n", encoding="utf-8")
    factory(project, "freeze", ticket)


def verify(project: Path, ticket: str, replay: str | None = None) -> dict:
    result = factory(project, "verify", ticket, *SESSION, "--timeout", "15")
    evidence = {e["check"]: e["result"] for e in result["evidence"]}
    direct = evidence.get(f".factory/tickets/{ticket}/examples/accept-case.py")
    old = "regress free/examples/accept-case.py"
    require(direct == "pass" and evidence.get(old) == replay, f"unexpected evidence: {evidence}")
    failures = {k for k, v in evidence.items() if v in ("fail", "error")}
    expected = "fail" if replay == "fail" else "pass"
    require(result["verdict"] == expected and failures == ({old} if expected == "fail" else set()),
            f"unexpected verdict: {evidence}")
    return dict(direct=direct, free_replay=evidence.get(old), verdict=result["verdict"])


def observe(project: Path) -> str:
    # Read the behaviour independently even when the frozen case does not ask.
    return run(project, sys.executable, "-B", "-c", IMPORTS + 'print(cleanup(book(0), stale=True)["status"])')


def experiment(root: Path) -> dict:
    base = root / "base"
    base.mkdir()
    run(base, "git", "init", "-q", "-b", "work")
    (base / "booking.py").write_text(BOOK, encoding="utf-8")
    (base / "cleanup.py").write_text(KEEP, encoding="utf-8")
    commit(base, "Base")
    factory(base, "setup")
    commit(base, "Set up verification")
    results = {"schema": 1}
    for case, example, replay in (("b_alone", None, None), ("narrow", NARROW, "pass"), ("lifecycle", LIFECYCLE, "fail")):
        project = shutil.copytree(base, root / case)
        trial = {}
        if example:
            intake(project, "free", example)
            (project / "booking.py").write_text(FREE, encoding="utf-8")
            trial["a_alone"] = verify(project, "free")
            trial["status_with_a_alone"] = observe(project)
            require(trial["status_with_a_alone"] == "confirmed", "A failed alone")
            commit(project, "A permits confirmed free bookings")
            for phase in ("report", "done"):
                factory(project, "run", "advance", "free", phase, *SESSION)
            require(factory(project, "regress")["active"] == ["free"], "A is not active")
        intake(project, "expire", ORDINARY)
        (project / "cleanup.py").write_text(EXPIRE, encoding="utf-8")
        trial["b"] = verify(project, "expire", replay)
        if example:
            trial["status_after_cleanup"] = observe(project)
            require(trial["status_after_cleanup"] == "cancelled", "interaction missing")
        if example == LIFECYCLE:
            (project / "cleanup.py").write_text(FIXED, encoding="utf-8")
            trial["repaired_b"] = verify(project, "expire", "pass")
            trial["status_after_repair"] = observe(project)
            require(trial["status_after_repair"] == "confirmed", "repair failed")
        results[case] = trial
    return results


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(experiment(Path(tmp).resolve()), indent=2, sort_keys=True))
