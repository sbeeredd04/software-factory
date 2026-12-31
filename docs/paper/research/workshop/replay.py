"""Replay scripted Stop events on two disposable projects. No agent receives a turn."""
import json
import os
import runpy
import subprocess
import sys
import tempfile
from pathlib import Path

CLI = Path(__file__).resolve().parents[4] / "plugins/factory/bin/sstack"
SESSION = "replay"
SUPPLIER = """import sys
from pathlib import Path
if sys.stdin.readline() == 'release\\n':
    Path('format.json').write_text('{"capacity": 3}\\n')
"""


def replay(root, change_display):
    project = root / "checkout"
    project.mkdir()
    env = {"PATH": os.environ["PATH"], "HOME": str(root), "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": os.devnull, "CLAUDE_CODE_SESSION_ID": SESSION}

    def run(*args, stdin=""):
        result = subprocess.run(args, cwd=project, env=env, input=stdin, text=True,
                                capture_output=True, timeout=20)
        # Stop can exit zero and allow stopping after an internal error.
        if result.returncode or result.stderr:
            raise RuntimeError((args, result.returncode, result.stdout, result.stderr))
        return result.stdout

    def cli(*args, data=None):
        raw = run(sys.executable, "-B", CLI, *args, stdin=json.dumps(data) if data else "")
        return json.loads(raw) if raw else None

    def stop(active=True):
        answer = cli("stop", data={"session_id": SESSION, "stop_hook_active": active,
                                   "last_assistant_message": "Waiting for release and clearance."})
        if answer is None:
            return "allow"
        assert answer["decision"] == "block" and answer["reason"]
        return answer["decision"]

    source, display = project / "cut.py", project / "display.txt"
    source.write_text("def lengths(units, path):\n    return -(-units // int(path.read_text()))\n")
    display.write_text("1\n")
    run("git", "init", "-q", "-b", "main")
    run("git", "config", "user.name", "replay")
    run("git", "config", "user.email", "replay")
    run("git", "add", "cut.py", "display.txt")
    run("git", "commit", "-qm", "Initial cutting calculation")
    cli("setup", "--portable", "--commit")
    opened = cli("begin", "cut", "--session", SESSION, "--lane", "fast", "--ask",
                 "Check fresh reads in cut.py. Wait for release and clearance before adding a format.")
    assert opened["phase"] == "build" and not opened["unattended"]

    job = ("run", "job", "cut", "--session", SESSION, "--job", "supplier", "--state")
    with subprocess.Popen([sys.executable, "-B", "-c", SUPPLIER], cwd=root, env=env,
                          stdin=subprocess.PIPE, text=True) as supplier:
        assert cli(*job, "started")["recorded"] is True
        baseline = cli("run", "show", "cut")
        head = run("git", "rev-parse", "HEAD")
        assert stop(False) == "block"

        lengths = runpy.run_path(str(source))["lengths"]
        capacity = root / "capacity.txt"
        observed = []
        for value in (4, 3):
            capacity.write_text(str(value))
            observed.append(lengths(8, capacity))
        assert observed == [2, 3]
        note = {"criterion": "Use the current capacity on each call.", "outcome": "refuted",
                "evidence": "At one path, changing capacity from 4 to 3 gave 2 then 3 lengths for 8 units.",
                "change": "The second call did not reuse the first capacity.",
                "next": "Wait for the supplier format and separate clearance."}
        saved = cli("progress", "cut", "--record", "--session", SESSION, data=note)
        assert saved["recorded"] and saved["count"] == 1 and saved["latest"]["outcome"] == "refuted"
        if change_display:
            display.write_text("2\n")
        status = run("git", "status", "--porcelain", "--", ".", ":(exclude).factory")
        assert status == (" M display.txt\n" if change_display else "")
        follow_up = stop()
        assert follow_up == ("block" if change_display else "allow")

        # Prime again so neither arm carries a new change into the shadow events.
        assert stop(False) == "block"
        release = root / "format.json"
        assert not release.exists()
        shadow = {"before_release": stop()}
        supplier.communicate("release\n", timeout=10)
        assert supplier.returncode == 0 and json.loads(release.read_text()) == {"capacity": 3}
        shadow["file_alone"] = stop()
        assert cli("run", "show", "cut") == baseline

    receipt = (*job, "finished", "--exit-code", str(supplier.returncode))
    assert cli(*receipt)["recorded"] is True
    shadow["completion"] = stop()
    finished = cli("run", "show", "cut")
    event = finished["history"][-1]
    assert event["event"] == "job" and event["detail"] == {"job": "supplier", "state": "finished", "exit_code": 0}
    assert finished == {**baseline, "history": [*baseline["history"], event]}
    assert cli(*receipt)["recorded"] is False
    shadow["duplicate"] = stop()
    assert cli("run", "show", "cut") == finished
    assert run("git", "rev-parse", "HEAD") == head
    assert run("git", "status", "--porcelain", "--", ".", ":(exclude).factory") == status
    assert shadow == {"before_release": "allow", "file_alone": "allow", "completion": "block", "duplicate": "allow"}
    return {"lengths": observed, "outcome": saved["latest"]["outcome"], "follow_up": follow_up, "shadow": shadow}


if __name__ == "__main__":
    if len(sys.argv) != 1 or not __debug__:
        raise SystemExit("Run python3 -B replay.py without arguments or optimization.")
    report = {"schema": 1}
    for name, change in (("quiet", False), ("display_changed", True)):
        with tempfile.TemporaryDirectory() as folder:
            report[name] = replay(Path(folder), change)
    print(json.dumps(report, indent=2, sort_keys=True))
