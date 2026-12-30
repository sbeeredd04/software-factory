"""Do the recorded principle and its executable check protect a new case?

Run from the repository root with Python 3.11+ and Git. All runs are local.
See correction.md for the predictions and the independent acceptance rule.
"""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import shutil
import tempfile

from composition import (
    BOOK, EXPIRE, FIXED, FREE, KEEP, NARROW, ORDINARY, SESSION, commit, factory,
    intake, observe, require, run,
)

RULES = {
    "payment": "Cancel every stale unpaid reservation.",
    "status": "Preserve every confirmed reservation through cleanup.",
}
CHECKS = """import unittest
from booking import book
from cleanup import cleanup

class Rules(unittest.TestCase):
    def test_payment(self):
        for before in (book(0), book(10)):
            if not before["paid"]:
                self.assertEqual(cleanup(before, stale=True)["status"], "cancelled")

    def test_status(self):
        for before in (book(0), dict(book(10), status="confirmed", paid=True)):
            if before["status"] == "confirmed":
                self.assertEqual(cleanup(before, stale=True)["status"], "confirmed")
"""
# (principle, run the planted-break test, replace a previous principle by id)
HISTORIES = {
    "none": (),
    "right_text": (("status", False, None),),
    "right_checked": (("status", True, None),),
    "wrong_checked": (("payment", True, None),),
    "unlinked_text": (("payment", True, None), ("status", False, None)),
    "unlinked_checked": (("payment", True, None), ("status", True, None)),
    "replaced_text": (("payment", True, None), ("status", False, "I1")),
    "replaced_checked": (("payment", True, None), ("status", True, "I1")),
}


def prepare(root):
    project = root / "base"
    project.mkdir()
    run(project, "git", "init", "-q", "-b", "work")
    (project / "booking.py").write_text(BOOK, encoding="utf-8")
    (project / "cleanup.py").write_text(FIXED, encoding="utf-8")
    (project / "decisions.py").write_text(CHECKS, encoding="utf-8")
    commit(project, "Existing reservations")
    factory(project, "setup")
    commit(project, "Set up verification")
    # Neither planted fault introduces free confirmations or uses a release candidate.
    # One never expires ordinary holds. The other expires even a paid reservation.
    for rule, code in (("payment", KEEP), ("status", EXPIRE.replace(' and not booking["paid"]', ''))):
        (project / "cleanup.py").write_text(code, encoding="utf-8")
        patch = run(project, "git", "diff", "--", "cleanup.py")
        (root / f"{rule}.patch").write_text(patch + "\n", encoding="utf-8")
        run(project, "git", "restore", "cleanup.py")
    return project


def record(project, rule, check, replaces):
    args = ("--supersedes", replaces) if replaces else ()
    entry = factory(project, "intent", "append", "--type", "principle", "--source", "developer",
                    "--text", RULES[rule], *args)
    commit(project, "Record developer principle")
    if check:
        result = factory(project, "principle", "prove", entry["id"], "--command",
                         f"python3 -B -m unittest decisions.Rules.test_{rule}",
                         "--break", str(project.parent / f"{rule}.patch"))
        require(result["proven"], f"planted fault was not distinguished: {result}")


def verify(project, cleanup):
    (project / "booking.py").write_text(FREE, encoding="utf-8")
    (project / "cleanup.py").write_text(cleanup, encoding="utf-8")
    result = factory(project, "verify", "free", *SESSION, "--timeout", "15")
    checks = {row["check"]: row["result"] for row in result["evidence"]}
    direct = checks[".factory/tickets/free/examples/accept-case.py"]
    require(direct == "pass", f"local example failed: {checks}")
    failed = [name for name, value in checks.items() if value == "fail"]
    require(all(name.startswith("principle ") for name in failed), f"unrelated failure: {checks}")
    require(result["verdict"] == ("fail" if failed else "pass"), f"unexpected outcome: {checks}")
    return dict(ticket=direct, after_cleanup=observe(project), verdict=result["verdict"],
                principles={k.split()[1]: v for k, v in checks.items() if k.startswith("principle ")})


def arm(base, name):
    project = shutil.copytree(base, base.parent / name)
    for rule, check, replaces in HISTORIES[name]:
        record(project, rule, check, replaces)
    live = factory(project, "intent", "show")
    state = factory(project, "principle", "show")
    intake(project, "free", NARROW + ORDINARY)
    # Identical starting state for both implementations, including frozen ticket and base.
    other = shutil.copytree(project, base.parent / (name + "-other"))
    return dict(history_length=live["version"], active=[e["id"] for e in live["active"]],
                advisory=state["advisory"], enforced=[row["principle"] for row in state["enforced"]],
                keep=verify(project, FIXED), cancel=verify(other, EXPIRE))


def experiment():
    with tempfile.TemporaryDirectory() as tmp:
        base = prepare(Path(tmp).resolve())
        with ThreadPoolExecutor(max_workers=4) as pool:
            rows = dict(zip(HISTORIES, pool.map(lambda name: arm(base, name), HISTORIES), strict=True))
        return dict(schema=1, histories=rows, rules=RULES)


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2, sort_keys=True))
