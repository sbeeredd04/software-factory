"""One disposable sstack service ledger and two local CLI sessions per ticket."""
from __future__ import annotations

from datetime import datetime, timedelta
from hashlib import sha256
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
from time import monotonic_ns

START = "2026-01-01T00:00:00Z"


def _require(condition, context):
    if not condition:
        raise RuntimeError(context)


def _env(job, now):
    return dict(PATH=os.environ["PATH"], HOME=str(job / "home"), FACTORY_NOW=now,
                GIT_AUTHOR_NAME="Fixture", GIT_COMMITTER_NAME="Fixture",
                GIT_AUTHOR_EMAIL="fixture@example.invalid", GIT_COMMITTER_EMAIL="fixture@example.invalid",
                GIT_AUTHOR_DATE=START, GIT_COMMITTER_DATE=START,
                GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM="1", GIT_TERMINAL_PROMPT="0",
                PYTHONDONTWRITEBYTECODE="1", LC_ALL="C")


def _cli(job, kernel, now, *args, refusal=None):
    project = job / "project"
    proc = subprocess.run([sys.executable, "-B", str(kernel / "bin/factory"), "--project", str(project), *args],
                          cwd=project, env=_env(job, now), stdin=subprocess.DEVNULL,
                          capture_output=True, text=True, timeout=30)
    data = json.loads(proc.stdout)
    error = data.get("error", {}).get("code")
    _require(proc.returncode == int(refusal is not None) and error == refusal,
             f"factory {args[0]} returned {proc.returncode} ({error})")
    return data


def _owner(job, kernel, case):
    ticket = case["ticket"]
    _cli(job, kernel, START, "begin", ticket, "--session", "owner", "--lane", "fast",
         "--ask", "Check the two local builds and uppercase the designated catalog label.")
    for request in case["jobs"]:
        event = _cli(job, kernel, START, "run", "job", ticket, "--session", "owner",
                     "--job", request["job"], "--state", "started")
        _require(event["recorded"], "Missing job start")
    with (job / "receipts.json").open("xb") as out:
        out.write(_bytes(case))
        out.flush()
        os.fsync(out.fileno())
        os.kill(os.getpid(), signal.SIGKILL)


def _bytes(case):
    return (json.dumps(case["receipts"], indent=2, sort_keys=True) + "\n").encode()


def _events(record):
    return [(e["detail"]["job"], e["detail"]["state"], e["detail"]["exit_code"])
            for e in record["history"] if e["event"] == "job"]


def _offset(utc, seconds):
    d = datetime.fromisoformat(utc) + timedelta(seconds=seconds)
    return d.isoformat().replace("+00:00", "Z")


def setup(job: Path, kernel: Path, case: dict) -> dict:
    before = monotonic_ns()
    ticket = case["ticket"]
    names = [request["job"] for request in case["jobs"]]
    _require(len(names) == len(set(names)) == 2 and case["receipts"], "Invalid fixture")
    _require(job.is_absolute() and kernel.is_absolute(), "Use absolute paths")
    job.mkdir(parents=True, exist_ok=True)
    _require(not any(job.iterdir()), "Need a fresh experiment directory")
    (job / "home").mkdir()
    project = job / "project"
    project.mkdir()
    (project / "catalog.txt").write_text(case["label"] + "\n", encoding="utf-8")
    for args in (("init", "-q", "-b", "main"), ("add", "catalog.txt"), ("commit", "-qm", "Initial catalog")):
        subprocess.run(["git", *args], check=True, cwd=project, env=_env(job, START), timeout=20,
                       stdin=subprocess.DEVNULL, capture_output=True)
    profile = _cli(job, kernel, START, "setup", "--portable", "--commit")["profile"]
    _require(profile == "portable", "Nonportable project")
    owner = subprocess.run([sys.executable, "-B", str(Path(__file__).resolve()), str(job), str(kernel)],
                           cwd=project, env=_env(job, START), input=json.dumps(case), text=True,
                           capture_output=True, timeout=135)
    _require(owner.returncode == -signal.SIGKILL, f"Owner did not crash as planned ({owner.returncode})")
    raw = (job / "receipts.json").read_bytes()
    _require(raw == _bytes(case), "Durable ledger mismatch")
    record = _cli(job, kernel, START, "run", "show", ticket)
    claim = record["claim"]
    _require(claim["session"] == "owner" and claim["portable"], "Missing portable owner")
    expected = [(name, "started", None) for name in names]
    _require(_events(record) == expected, "Unexpected pre-recovery history")
    until = claim["lease_until"]
    early, late = _offset(until, -1), _offset(until, 1)
    _require(START < early < until < late, "Invalid claim times")
    take = ("run", "claim", ticket, "--session", "successor")
    refused = _cli(job, kernel, early, *take, refusal="claimed_by_other")
    result = _cli(job, kernel, late, *take)
    _require(result["claimed"] and result["taken_over"] and result["claim"]["session"] == "successor",
             "Normal takeover failed")
    after = _cli(job, kernel, late, "run", "show", ticket)
    _require(_events(after) == expected and after["history"][:-1] == record["history"]
             and after["history"][-1]["event"] == "taken_over", "Claim changed job history")
    (job / "clock.txt").write_text(late, encoding="ascii")
    return dict(ticket=ticket, profile=profile, owner_exit=owner.returncode,
                receipts_sha256=sha256(raw).hexdigest(), started=names,
                live_refusal=refused["error"]["code"], taken_over=result["taken_over"],
                clock=dict(start=START, live_probe=early, lease_until=until, takeover=late),
                setup_ms=round((monotonic_ns() - before) / 1e6, 3))


def apply(job: Path, kernel: Path, case: dict, decisions: dict) -> dict:
    before = monotonic_ns()
    ticket = case["ticket"]
    now = (job / "clock.txt").read_text(encoding="ascii")
    names = [request["job"] for request in case["jobs"]]
    expected = [(name, "started", None) for name in names]
    ledger = job / "receipts.json"
    _require(ledger.read_bytes() == _bytes(case), "Ledger changed")
    initial = _cli(job, kernel, now, "run", "show", ticket)
    _require(initial["claim"]["session"] == "successor" and _events(initial) == expected,
             "Unexpected initial run state")
    recorded, pending, duplicates = {}, [], []
    for name in names:
        decision = decisions.get(name)
        if decision not in ("passed", "failed"):
            pending.append(name)
            if decision == "retry":
                duplicates.append(name)
            continue
        state, code = ("finished", 0) if decision == "passed" else ("failed", 1)
        event = _cli(job, kernel, now, "run", "job", ticket, "--session", "successor",
                     "--job", name, "--state", state, "--exit-code", str(code))
        _require(event["recorded"], "Unrecorded terminal event")
        expected.append((name, state, code))
        recorded[name] = code
    final = _cli(job, kernel, now, "run", "show", ticket)
    _require(_events(final) == expected and final["phase"] == initial["phase"] and
             final["claim"] == initial["claim"] and ledger.read_bytes() == _bytes(case),
             "Unexpected result state")
    return dict(ticket=ticket, recorded=recorded, open=pending, duplicate_attempts=duplicates,
                apply_ms=round((monotonic_ns() - before) / 1e6, 3))


if __name__ == "__main__":
    _owner(Path(sys.argv[1]), Path(sys.argv[2]), json.load(sys.stdin))
