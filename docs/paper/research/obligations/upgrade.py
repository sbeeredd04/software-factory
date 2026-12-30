"""Replay a same-checkout upgrade against two real kernels, without launching an editor."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[3]
LEDGER = HERE.parent / "delivery" / "ledger"
BRIEF = {
    "objective": "Calculate the number of return journeys",
    "criteria": ["Count complete pairs"],
    "protected": ["Existing rider totals"],
    "remaining": ["Count transfers"],
    "constraints": ["Keep results local"],
    "jobs": ["reconcile-17"],
    "next": "Check whether reconciliation finished",
}


def exercise(root, profile):
    repo = root / profile
    repo.mkdir()
    env = dict(HOME=str(root), PATH=os.environ["PATH"], GIT_CONFIG_NOSYSTEM="1",
               GIT_CONFIG_GLOBAL=os.devnull, FACTORY_NOW="2026-01-01T00:00:00Z",
               PYTHONDONTWRITEBYTECODE="1")

    def git(*args):
        subprocess.run(["git", *args], cwd=repo, env=env, check=True, capture_output=True)

    def run(version, *args, data=None, error=None):
        proc = subprocess.run([sys.executable, "-B", root / version / "bin/factory", *args],
                              cwd=repo, env=env, input=json.dumps(data) if data else "",
                              check=False, capture_output=True, text=True)
        result = json.loads(proc.stdout)
        if error:
            assert proc.returncode == 1 and result["error"]["code"] == error, result
            return result["error"]["code"]
        assert proc.returncode == 0, result
        return result

    git("init", "-q", "-b", "main")
    git("config", "user.name", "bench")
    git("config", "user.email", "bench@example.invalid")
    git("commit", "-qm", "start", "--allow-empty")
    setup = ["setup", "--portable"] if profile == "portable" else ["setup"]
    run("prior", *setup)
    run("prior", *setup, "--commit")
    run("prior", "begin", "trip", "--session", "owner", "--ask", "Continue demand reports", "--lane", "fast")
    action = ["assignment", "trip", "--session", "owner"]
    run("prior", *action, "--record", data=BRIEF)
    shared = run("prior", *action, "--export")
    path = repo / "sstack-handoffs" / "trip.json"
    path.parent.mkdir()
    path.write_text(json.dumps(shared))
    git("add", str(path.relative_to(repo)))
    git("commit", "-qm", "save approved handoff")
    trimmed = {**BRIEF, "constraints": [], "jobs": []}
    run("prior", *action, "--record", data=trimmed)
    assert run("prior", *action, "--export")["brief"] == trimmed
    status = run("current", *action)
    assert status["local_stale"] and not status["portable_reviewed"]
    assert status["attention_fields"] == ["constraints", "jobs"]
    blocked = run("current", *action, "--export", error="stale_assignment")
    lost = run("current", *action, "--record", data=trimmed, error="scope_changed")
    assert json.loads(path.read_text()) == shared
    run("current", *action, "--record", data=BRIEF)
    restored = run("current", *action, "--export")
    assert restored["brief"] == BRIEF and set(restored) == {"schema", "ticket", "brief", "revision"}
    return {"prior_export_omits": ["constraints", "jobs"], "upgrade_export": blocked,
            "upgrade_record": lost, "original_restored": True, "shared_file_preserved": True}


def main():
    with tempfile.TemporaryDirectory() as folder:
        root = Path(folder)
        subprocess.run([sys.executable, "-B", LEDGER / "rebuild.py", root], check=True, stdout=subprocess.PIPE)
        shutil.copytree(ROOT / "plugins" / "factory", root / "current", ignore=shutil.ignore_patterns("__pycache__"))
        return {"schema": 1, "profiles": {p: exercise(root, p) for p in ("default", "portable")}}


if __name__ == "__main__":
    print(json.dumps(main(), indent=2, sort_keys=True))
