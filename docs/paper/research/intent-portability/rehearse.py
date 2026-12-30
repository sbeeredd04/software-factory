"""Offline check with Python 3.11+ and Git. Run from this folder with
python3 -B rehearse.py > rehearsal.json. Only disposable repositories are changed.
"""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

ROOT = Path(__file__).resolve().parents[4]
PACK = ROOT / "scripts/host_pack.py"
KERNEL = ROOT / "plugins/factory/bin/sstack"
OWNER = ("--session", "builder")
READER = ("--session", "reader")
HANDOFF = "sstack-handoffs/greeting.json"
CHECK = "python3 -m unittest -v"
BASE = 'def greet(name):\n    return "Hello " + name\n'
TEST = '''import unittest
from greeting import greet


class Greeting(unittest.TestCase):
    def test_named(self):
        self.assertEqual(greet("A"), "Hello A")
'''
NEW = '''
    def test_empty(self):
        self.assertEqual(greet(""), "Hello Guest")
'''
CRITERIA = ["An empty name gives Hello Guest."]
BRIEF = {"objective": "Greet visitors without a name.", "criteria": CRITERIA,
         "protected": ["A still receives Hello A."], "remaining": CRITERIA,
         "next": "Add the empty-name regression test."}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(project, *args, stdin="", expected=0):
    env = dict(PATH=str(project.parent / "bin") + os.pathsep + os.environ["PATH"],
               HOME=str(project.parent), PYTHONDONTWRITEBYTECODE="1",
               GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_ALLOW_PROTOCOL="file",
               GIT_AUTHOR_NAME="fixture", GIT_COMMITTER_NAME="fixture",
               GIT_AUTHOR_EMAIL="fixture", GIT_COMMITTER_EMAIL="fixture")
    result = subprocess.run(args, cwd=project, env=env, text=True, capture_output=True,
                            input=stdin, timeout=45)
    if result.returncode != expected:
        raise RuntimeError(f"{Path(args[0]).name} failed ({result.returncode}): "
                           f"{result.stdout[-500:]} {result.stderr[-300:]}")
    return result


def git(project, *args):
    return run(project, "git", *args).stdout.strip()


def kernel(project, *args, **kwargs):
    return json.loads(run(project, sys.executable, "-B", KERNEL, "--project", project, *args, **kwargs).stdout)


def pack(project, action):
    data = json.loads(run(project, sys.executable, "-B", PACK, action, "--project", project).stdout)
    require(data["ok"] and data["expected"] == 16 and not data["conflicts"] and not data["missing"], action)
    return data


def inspect(project):
    require(pack(project, "check")["discovery"] == "unverified", "discovery")
    count = len(list((project / ".agents/skills").glob("*/SKILL.md")))
    require(count == 16, "skill count")
    doctor = kernel(project, "doctor")
    require(doctor["profile"] == "portable" and doctor["healthy"], "portable profile")
    return count


def tests(project, count, expected=0):
    result = run(project, *CHECK.split(), expected=expected)
    require(f"Ran {count} test" in result.stderr and "test_named" in result.stderr, "named test")
    if expected:
        require("FAIL: test_empty" in result.stderr and "failures=1" in result.stderr, "regression")
    return result.returncode


def rehearse(folder):
    (folder / "bin").mkdir()
    (folder / "bin/python3").symlink_to(sys.executable)
    project, clone = folder / "work", folder / "clone"
    project.mkdir()
    git(project, "init", "-qb", "main")
    (project / "greeting.py").write_text(BASE)
    (project / "test_greeting.py").write_text(TEST)
    baseline = tests(project, 1)
    installed = pack(project, "install")
    require(len(installed["created"]) == 16, "install")
    git(project, "add", "greeting.py", "test_greeting.py", ".agents/skills")
    git(project, "commit", "-qm", "chore: seed greeting and portable skills")
    kernel(project, "setup", "--portable")
    kernel(project, "config", "set-checks", "--test", CHECK)
    setup = kernel(project, "setup", "--portable", "--commit")
    require(setup["committed"]["sha"] == git(project, "rev-parse", "HEAD"), "setup commit")
    skills = inspect(project)
    kernel(project, "begin", "greeting", *OWNER, "--lane", "fast", "--ask", BRIEF["objective"])
    require(kernel(project, "assignment", "greeting", *OWNER)["execution"] == "owned", "ownership")
    record = ("assignment", "greeting", "--record", *OWNER)
    require(kernel(project, *record, stdin=json.dumps(BRIEF))["recorded"], "initial brief")

    (project / "test_greeting.py").write_text(TEST + NEW)
    red = tests(project, 2, 1)
    (project / "greeting.py").write_text(BASE.replace("+ name", '+ (name or "Guest")'))
    green = tests(project, 2)
    git(project, "add", "greeting.py", "test_greeting.py")
    git(project, "commit", "-qm", "fix: greet visitors with empty names")
    complete = dict(BRIEF, completed=CRITERIA, remaining=[], next="Recheck both greetings in a fresh clone.")
    require(kernel(project, *record, stdin=json.dumps(complete))["recorded"], "updated brief")
    share = kernel(project, "assignment", "greeting", "--export", *OWNER)
    require(share == dict(schema=1, ticket="greeting", revision=git(project, "rev-parse", "HEAD"),
                          brief=complete), "export fields")
    (project / HANDOFF).parent.mkdir()
    (project / HANDOFF).write_text(json.dumps(share, indent=2, sort_keys=True) + "\n")
    git(project, "add", HANDOFF)
    git(project, "commit", "-qm", "docs: record greeting handoff")
    tip = git(project, "rev-parse", "HEAD")
    verdict = kernel(project, "verify", "greeting", *OWNER)
    require(verdict["verdict"] == "pass" and not git(project, "remote"), "local verification")
    seal = kernel(project, "seal", "greeting", *OWNER)
    require(seal["phase"] == "done" and seal["sealed"] and not seal["pushed"]
            and seal["report"]["head"] == tip, "local seal")

    git(project, "clone", "-q", "--no-local", "--single-branch", str(project), str(clone))
    require(git(clone, "rev-parse", "HEAD") == tip, "sealed revision")
    require(kernel(clone, "repair")["remaining"] == [], "repair")
    copied = inspect(clone)
    view = kernel(clone, "assignment", "greeting", *READER)
    require(view["portable"] == share and view["portable_tree_matches"], "handoff")
    require(view["execution"] == "unconfirmed" and view["run"] is None and view["local"] is None
            and "local_ticket" not in view and not (clone / ".factory/authority.toml").exists(), "private state")
    require(kernel(clone, "focus", *READER)["ticket"] is None, "focus")
    require(kernel(clone, "next", "--ticket", "greeting", *READER)["ticket"] is None, "selection")
    denied = kernel(clone, "assignment", "greeting", "--export", *READER, expected=1)
    rerun = tests(clone, 2)
    require(not git(clone, "status", "--porcelain"), "dirty clone")
    require(all(not os.path.lexists(tree / path) for tree in (project, clone)
                for path in (".claude", ".cursor", ".codex")), "host settings")
    return {"schema": 1, "profile": setup["profile"], "host_discovery": installed["discovery"],
            "skills": {"source": skills, "clone": copied}, "host_directories_created": False,
            "test_exits": {"baseline": baseline, "regression": red, "fixed": green, "clone": rerun},
            "verify": verdict["verdict"], "seal": seal["phase"], "pushed": seal["pushed"],
            "clone": {"same_commit": True, "same_brief": True, "execution": view["execution"],
                      "run": view["run"], "portable_tree_matches": view["portable_tree_matches"],
                      "reader_export_error": denied["error"]["code"]}}


if __name__ == "__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(rehearse(Path(tmp).resolve()), indent=2, sort_keys=True))
