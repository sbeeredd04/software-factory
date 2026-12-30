"""Compare unmodified Stop decisions in two fresh sessions for each phase."""
from __future__ import annotations

import concurrent.futures
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[4]
sys.path.insert(0, str(ROOT/"scripts"))
from observe_progress import compare, observe

CLI = ROOT/"plugins/factory/bin/factory"


def run(project, phase, shadow):
    env = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
           "PYTHONDONTWRITEBYTECODE": "1", "CLAUDE_CODE_SESSION_ID": "demo",
           "FACTORY_NOW": "2026-12-01T12:00:00Z"}
    def cmd(*args, stdin=None):
        return subprocess.run(args, cwd=project, env=env, input=stdin, text=True,
                              check=True, capture_output=True, timeout=15).stdout

    def call(*args, stdin=None):
        return cmd(CLI, *args, stdin=stdin)

    def stop(active):
        msg = dict(session_id="demo", stop_hook_active=active, last_assistant_message="Still working.")
        result = call("stop", stdin=json.dumps(msg))
        return json.loads(result)["decision"] if result.strip() else "allow"

    source = project/"balance.py"
    source.write_text("from currency import places\ndef net(rows): return round(sum(rows), places)\n")
    side = project/"notes.md"
    helper = project/"currency.py"
    helper.write_text("places = 2\n")
    cmd("git","init","-q","-b","main")
    cmd("git","config","user.name","bench")
    cmd("git","config","user.email","bench")
    cmd("git","add",".")
    cmd("git","commit","-qm","Initial amount")
    call("setup")
    call("setup","--commit")
    call("begin","balance","--session","demo","--lane","fast","--ask","Ignore blank charges in balance.py.")
    if phase == "verify":
        call("run","advance","balance",phase,"--session","demo")
    active = stop(False)
    assert active == "block"

    def snapshot():
        return observe(project,"balance","Ignore blank charges",["balance.py"],CLI) if shadow else None
    previous = snapshot()
    rows = []
    def record(action):
        nonlocal previous
        current = snapshot()
        row = {"action":action, "decision":stop(True)}
        if shadow:
            row["signal"] = compare(previous, current)["signal"]
        rows.append(row)
        previous = current

    for i in range(5):
        side.write_text(f"Note {i}\n")
        record("side_edit")
    for i in range(2):
        stamp = side.stat().st_mtime_ns + 1000000
        os.utime(side, ns=(stamp,stamp))
        record("side_touch")
    for name in ("nums", "vals"):
        source.write_text(f"from currency import places\ndef net({name}): return round(sum({name}), places)\n")
        record("source_edit")
    for i in range(3):
        stamp = source.stat().st_mtime_ns + 1000000
        os.utime(source, ns=(stamp,stamp))
        record("source_touch")
    for state, code in (("started", []), ("finished", ["--exit-code", "0"])):
        call("run","job","balance","--session","demo","--state",state,"--job","test",*code)
        record("job_"+state)
    record("unchanged")
    def charge():
        return cmd(sys.executable, "-B", "-c", "import balance;print(balance.net([1.234]))").strip()
    assert charge() == "1.23"
    helper.write_text("places = 3\n")
    assert charge() == "1.234"
    record("undeclared_dependency")
    cmd("git","show","HEAD:balance.py")
    record("read_without_note")
    call("progress","balance","--record","--session","demo",stdin=json.dumps(dict(
        criterion="Ignore blank charges", outcome="refuted", evidence="Empty input yields zero.",
        change="An empty list alone does not explain the failure.", next="Try a blank row.")))
    record("refutation_note")
    run_data = json.loads(call("run","show","balance"))
    assert run_data["phase"] == phase and run_data["attempts"] == 0
    protected = dict(files=[x.read_text() for x in (source,side,helper)],
                     state=[(r["event"],r["phase"]) for r in run_data["history"]],
                     status=cmd("git","status","--porcelain"))
    return rows, protected


def exercise(phase):
    with tempfile.TemporaryDirectory() as a, tempfile.TemporaryDirectory() as b:
        plain, untouched = run(Path(a), phase, False)
        measured, observed = run(Path(b), phase, True)
    assert untouched == observed
    assert plain == [{k:v for k,v in r.items() if k!="signal"} for r in measured]
    return {"same_decisions": True, "same_product_and_transitions": True, "pairs": measured}


if __name__ == "__main__":
    for line in (HERE/"frozen.sha256").read_text().splitlines():
        expected, filename = line.split("  ")
        assert hashlib.sha256((HERE/filename).read_bytes()).hexdigest() == expected
    phases = ("build","verify")
    with concurrent.futures.ThreadPoolExecutor(2) as pool:
        result = dict(zip(phases, pool.map(exercise, phases)))
    print(json.dumps(dict(schema=1, phases=result), indent=2, sort_keys=True))
