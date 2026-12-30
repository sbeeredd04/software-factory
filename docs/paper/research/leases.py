"""Race real factory processes on a single ticket in a temporary Git project.

    python3.12 -B docs/paper/research/leases.py > docs/paper/research/leases.json

Requires Python 3.11+, Git and POSIX pipes. As in tests/test_runs_gates.py,
each competitor uses a distinct session label in one local checkout. A pipe
releases the contenders together but the scheduler determines their order.
The clock is fixed. No crash, network filesystem, clock skew, expiry during
a write or fairness over repeated retries is tested. Success demonstrates
one owner making progress in the observed runs, not a liveness proof.
"""

from __future__ import annotations

import json
import os
import select
import subprocess
import sys
import tempfile
import time
from collections import Counter
from contextlib import ExitStack
from pathlib import Path

CLI = Path(__file__).resolve().parents[3] / "plugins" / "factory" / "bin" / "factory"
TICKET = "lease-trial"
START = "2026-01-01T00:00:00Z"
LATER = "2026-01-01T02:00:00Z"
REPEATS = 10
WIDTHS = (2, 4, 8)
TIMEOUT = 60

# Signal ready before waiting for the start byte, then replace this process
# with the actual CLI. Both control descriptors close before the exec.
LAUNCH = """
import os, sys
ready, start = map(int, sys.argv[1:3])
os.write(ready, b'r')
os.close(ready)
if os.read(start, 1) != b'g':
    sys.exit(3)
os.close(start)
os.execv(sys.executable, [sys.executable, '-B', *sys.argv[3:]])
"""


def require(ok: bool, message: str) -> None:
    if not ok:
        raise RuntimeError(message)


def environment(project: Path, now: str) -> dict:
    # Inherit no project, session, Git directory, user configuration or credentials.
    return dict(PATH=os.environ["PATH"], HOME=str(project), FACTORY_NOW=now,
                GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull)


def command(project: Path, *args: str) -> list[str]:
    return [str(CLI), "--project", str(project), "run", *args]


def run(project: Path, now: str, *args: str) -> dict:
    proc = subprocess.run([sys.executable, "-B", *command(project, *args)], cwd=project,
                          env=environment(project, now), timeout=TIMEOUT, capture_output=True)
    require(proc.returncode == 0, f"unexpected refusal on {args[0]}")
    return json.loads(proc.stdout)


def remaining(deadline: float) -> float:
    seconds = deadline - time.monotonic()
    require(seconds > 0, "race timed out")
    return seconds


def race(project: Path, sessions: list[str], *args: str) -> dict[str, tuple[int, dict]]:
    deadline = time.monotonic() + TIMEOUT
    processes = {}
    results = {}
    with ExitStack() as stack:
        ready, signal = os.pipe()
        stack.callback(os.close, ready)
        stack.callback(os.close, signal)
        start, release = os.pipe()
        stack.callback(os.close, start)
        stack.callback(os.close, release)
        try:
            for session in sessions:
                cmd = command(project, *args, "--session", session)
                processes[session] = subprocess.Popen(
                    [sys.executable, "-B", "-c", LAUNCH, str(signal), str(start), *cmd],
                    pass_fds=(signal, start), cwd=project, env=environment(project, LATER),
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL)
            for _ in sessions:
                readable, _, _ = select.select([ready], [], [], remaining(deadline))
                require(bool(readable) and os.read(ready, 1) == b"r", "missing contender")
            require(os.write(release, b"g" * len(sessions)) == len(sessions), "incomplete release")
            for session, proc in processes.items():
                out, _ = proc.communicate(timeout=remaining(deadline))
                results[session] = proc.returncode, json.loads(out)
        finally:
            for proc in processes.values():
                if proc.poll() is None:
                    proc.kill()
                    proc.communicate()
    return results


def rejected(result: tuple[int, dict]) -> bool:
    code, data = result
    return code == 1 and data.get("error", {}).get("code") == "claimed_by_other"


def trial(project: Path, width: int, expired: bool) -> Counter:
    subprocess.run(["git", "init", "-q", "-b", "main"], cwd=project, env=environment(project, START),
                   timeout=TIMEOUT, check=True)
    # No patch is built. The run uses the same placeholder base as the fresh-claim test.
    run(project, START, "create", TICKET, "--branch", "feat/lease", "--base-sha", "abc")
    if expired:
        first = run(project, START, "claim", TICKET, "--session", "original")
        require(first["claim"]["lease_until"] < LATER, "initial lease still live")

    sessions = [f"worker-{i}" for i in range(width)]
    claims = race(project, sessions, "claim", TICKET)
    winners = [s for s, (code, _) in claims.items() if code == 0]
    require(len(winners) == 1, "winner count differs from one")
    winner = winners[0]
    success = claims[winner][1]
    losers = [s for s in sessions if s != winner]
    require(all(rejected(claims[s]) for s in losers), "unexpected claim response")
    require(success["claimed"] and success["taken_over"] is expired, "wrong claim outcome")

    folder = project / ".factory" / "runs"
    record, lock = folder / f"{TICKET}.json", folder / f"{TICKET}.lock"
    before = record.read_bytes(), lock.read_bytes()
    saved, lease = map(json.loads, before)
    require(lease == success["claim"] and lease["session"] == winner, "wrong lock owner")
    require(saved["claim"] == {k: v for k, v in lease.items() if k != "worktree"}, "claim disagreement")
    events = ["created", "claimed"] + (["taken_over"] if expired else [])
    require([h["event"] for h in saved["history"]] == events, "unexpected claim history")
    detail = saved["history"][-1]["detail"]
    require(detail["session"] == winner and detail["previous"] == ("original" if expired else None),
            "wrong predecessor or winner")
    require(saved["phase"] == "ground" and not list(folder.glob("*.claim.tmp")), "unclean claim")

    # Try the same otherwise legal phase change before the winner makes it.
    outsiders = losers + (["original"] if expired else [])
    attempts = race(project, outsiders, "advance", TICKET, "plan")
    require(all(rejected(attempts[s]) for s in outsiders), "non-owner write not refused")
    require(before == (record.read_bytes(), lock.read_bytes()), "rejected batch changed run or lock")
    run(project, LATER, "advance", TICKET, "plan", "--session", winner)
    after = json.loads(record.read_bytes())
    require(after["phase"] == "plan" and after["history"][:-1] == saved["history"]
            and after["history"][-1]["event"] == "advanced" and lock.read_bytes() == before[1],
            "winner failed to advance cleanly")

    return Counter(races=1, contenders=width, unique_winners=1, takeovers=int(expired),
                   losing_claims_rejected=len(losers), losing_writes_rejected=len(losers),
                   prior_owner_writes_rejected=int(expired), unchanged_after_rejections=1,
                   winner_advances=1)


def measure() -> dict:
    cells = []
    totals = Counter()
    for expired in (False, True):
        for width in WIDTHS:
            counts = Counter()
            for _ in range(REPEATS):
                with tempfile.TemporaryDirectory() as temp:
                    counts.update(trial(Path(temp).resolve(), width, expired))
            cells.append(dict(initial="expired" if expired else "fresh", width=width, **counts))
            totals.update(counts)
    return dict(schema=1, races_per_cell=REPEATS, cells=cells, totals=totals)


if __name__ == "__main__":
    print(json.dumps(measure(), sort_keys=True, indent=2))
