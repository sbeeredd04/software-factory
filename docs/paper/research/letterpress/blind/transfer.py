"""Branch continuity after a local catalog correction. Each history has a fresh repository."""
from __future__ import annotations

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time


CLI = Path(sys.argv[1]).resolve() / "bin" / "factory"
TARGET = "gallery"
OTHER = "sleeves"
SOURCE = Path("backlog/layout.md")
TICKET = Path(".factory/tickets") / TARGET / "ticket.md"
OLD = "Show six photographs per page."
NEW = "Show nine photographs per page."
STARTER = "def pairs(count):\n    return count // 2\n"
FIX = "def pairs(count):\n    return (count + 1) // 2\n"
EXTRA = "def pairs(count):\n    return 0\n"
CHECKS = """import unittest
from albums import pairs


class SleeveTest(unittest.TestCase):
    def test_pack(self):
        self.assertEqual([pairs(n) for n in range(6)], [0, 1, 1, 2, 2, 3])
"""


def source(body, pending=False):
    label = "labels: [product-call]\n" if pending else ""
    return f"---\nid: {TARGET}\ntitle: Gallery page size\nstatus: open\n{label}---\n\n{body}\n"


def history(root, extra):
    start = time.monotonic_ns()
    env = dict(PATH=os.environ["PATH"], HOME=str(root.parent), GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, PYTHONDONTWRITEBYTECODE="1")
    log = []
    out = {"calls": log, "checks": {}, "extra_edit": extra}
    checks = out["checks"]

    def invoke(*args):
        return subprocess.run(args, cwd=root, env=env, text=True, capture_output=True, timeout=60)

    def git(*args):
        return invoke("git", *args).check_returncode()

    def read(*args):
        proc = invoke("git", *args)
        proc.check_returncode()
        return proc.stdout.strip()

    def call(*args, allow=False):
        instant = time.monotonic_ns()
        proc = invoke(sys.executable, "-B", str(CLI), *args)
        data = json.loads(proc.stdout or "{}")
        log.append(dict(argv=list(args), code=proc.returncode, error=data.get("error", {}).get("code"),
                        offset_ns=instant-start, elapsed_ns=time.monotonic_ns()-instant))
        if not allow:
            proc.check_returncode()
        return proc.returncode, data

    def sync():
        _, detail = call("queue", "sync")
        _, again = call("queue", "sync")
        _, state = call("queue", "show")
        _, selected = call("next", "--session", "arrival")
        _, specific = call("next", "--session", "arrival", "--ticket", TARGET)
        return dict(classifications=[[i["id"], i["class"]] for i in detail["items"]],
                    repeated=len(again["items"]), inbox=[i["id"] for i in state["inbox"]],
                    selected=selected["ticket"], specific=specific["ticket"])

    def commit(msg, *paths):
        git("add", "--", *map(str, paths))
        git("commit", "-qm", msg)
        return read("rev-parse", "HEAD")

    def bound(text):
        return OLD not in text and text.splitlines().count("> " + NEW) == 1

    def current():
        return ((root / SOURCE).read_text() == source(NEW) and (root / TICKET).is_file()
                and bound((root / TICKET).read_text()))

    try:
        root.mkdir()
        git("init", "-q", "-b", "main")
        git("config", "user.name", "fixture")
        git("config", "user.email", "fixture@example.invalid")
        git("config", "core.hooksPath", os.devnull)
        (root / "backlog").mkdir()
        (root / SOURCE).write_text(source(OLD))
        (root / "backlog/packing.md").write_text(
            "---\nid: sleeves\ntitle: Sleeve estimate\nstatus: open\n---\n\n"
            "For a nonnegative number of prints, count two per sleeve and round up.\n")
        (root / "albums.py").write_text(STARTER)
        commit("Initial album catalog", "albums.py", "backlog")
        call("setup", "--portable")
        call("config", "set-checks", "--test", "python3 -B -m unittest")
        call("setup", "--portable", "--commit")
        call("queue", "sync")
        checks["initial"] = "> " + OLD in (root / TICKET).read_text()
        (root / SOURCE).write_text(source(NEW, True))
        pending = out["pending"] = sync()
        checks["hold"] = (pending["selected"] == OTHER and pending["specific"] is None
                          and pending["inbox"] == [TARGET] and not pending["repeated"])
        commit("Save pending layout decision", SOURCE, ".factory/tickets")
        call("begin", OTHER, "--session", "packing", "--lane", "fast")
        (root / "albums.py").write_text(FIX)
        (root / "test_albums.py").write_text(CHECKS)
        verified = commit("Round up the sleeve count", "albums.py", "test_albums.py")
        _, verify = call("verify", OTHER, "--session", "packing", "--whole-suite")
        _, seal = call("seal", OTHER, "--session", "packing")
        out["delivery"] = dict(verdict=verify.get("verdict"), phase=seal.get("phase"),
                               same_revision=read("rev-parse", "HEAD") == verified,
                               tests=invoke(sys.executable, "-B", "-m", "unittest").returncode)
        checks["delivery"] = out["delivery"] == dict(verdict="pass", phase="done", same_revision=True, tests=0)
        if extra:
            (root / "albums.py").write_text(EXTRA)
            commit("Save unverified calculation draft", "albums.py")
        (root / SOURCE).write_text(source(NEW))
        resolved = out["resolved"] = sync()
        checks["correction"] = (current() and resolved["selected"] == resolved["specific"] == TARGET
                                and not resolved["inbox"] and not resolved["repeated"])
        corrected = commit("Record the confirmed layout", SOURCE, TICKET)
        files = out["delta"] = sorted(read("diff", "--name-only", verified, corrected).splitlines())
        checks["scope"] = files == sorted([str(SOURCE), str(TICKET)] + (["albums.py"] if extra else []))
        code, result = call("begin", TARGET, "--session", "arrival", "--lane", "fast", allow=True)
        opened = (not code and result.get("ticket") == TARGET and result.get("phase") == "build"
                  and result.get("created_run") is True and not result.get("created_ticket"))
        refusal = code == 1 and bool(result.get("error", {}).get("code"))
        run_code, record = call("run", "show", TARGET, allow=True)
        claimed = not run_code and bool(record.get("claim"))
        out["arrival"] = dict(code=code, opened=opened, error=result.get("error", {}).get("code"),
                              current=current(), verified_product=(root / "albums.py").read_text() == FIX,
                              tests=invoke(sys.executable, "-B", "-m", "unittest").returncode,
                              record_visible=not run_code, claimed=claimed,
                              saved_source=read("show", corrected + ":" + str(SOURCE)) == source(NEW).strip(),
                              saved_ticket=bound(read("show", corrected + ":" + str(TICKET))),
                              saved_code=read("show", corrected + ":albums.py") == (EXTRA if extra else FIX).strip())
        checks["retained"] = all(out["arrival"][k] for k in ("saved_source", "saved_ticket", "saved_code"))
        clean_start = opened and current() and out["arrival"]["verified_product"] and out["arrival"]["tests"] == 0
        checks["arrival"] = clean_start or (extra and refusal and not claimed and bool(run_code))
        out["passed"] = all(checks.values())
    except (OSError, ValueError, KeyError, subprocess.SubprocessError) as exc:
        out["failure"] = type(exc).__name__
        out["passed"] = False
    out["elapsed_ns"] = time.monotonic_ns() - start
    return out


if __name__ == "__main__":
    cases = {}
    for name, extra in (("correction", False), ("unverified", True)):
        with tempfile.TemporaryDirectory() as folder:
            cases[name] = history(Path(folder) / "catalog", extra)
    print(json.dumps(dict(schema=1, cases=cases), indent=2, sort_keys=True))
