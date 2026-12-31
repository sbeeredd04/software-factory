"""Run with Python 3.11+ and paths to baseline, candidate. Baseline alone preflights."""
import argparse
import gc
import hashlib
import json
import os
import subprocess
import sys
import time
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

BASE = "e258748dc6bf28e370d06c800c05b42456583795"
SOURCE = "plugins/factory/factory_cli/improve.py"
EXPECTED = "a5eb42d8155ef56000e6dcec2ca288cabfbbe3573e0f782273f6ce4b281e098f"
ARMS = ("baseline", "first", "contrast", "candidate")
ORDER = ("0132", "1203", "2310", "3021")
CASES = ([("easy", 64)] + [("miss", n) for n in (256, 512, 1024, 2048)] +
         [(name, 1024) for name in ("empty", "easy", "hidden", "both", "recovered",
                                    "global", "overlap", "settled")])


def utc():
    return datetime.now(timezone.utc).isoformat(timespec="milliseconds").replace("+00:00", "Z")


def digest(data):
    return hashlib.sha256(data).hexdigest()


def inventory(case, n):
    def event(outcome, *commands):
        rows = [{"check": "build", "command": cmd, "result": outcome} for cmd in commands]
        return {"event": "verdict", "detail": {"verdict": outcome, "evidence": rows}}

    def failure(name, fixed, *commands):
        history = [event("fail", *commands)]
        if fixed:
            history.append(event("pass", *commands))
        return {"ticket": name, "history": history}

    records = [failure("a", case in ("recovered", "settled"), "run root")]
    for i in range(n):
        match = (case == "easy" or (case in ("hidden", "global") and i == n - 1)
                 or (case == "both" and i < 2) or (case == "recovered" and i in (1, 2))
                 or (case == "settled" and i > 0))
        fixed = not ((case in ("hidden", "global") and match) or (case == "both" and i == 0)
                     or (case == "recovered" and i in (0, 2)))
        commands = ["run root" if match else f"run peer-{i}"]
        if case == "overlap":
            commands = ["run left", "run right"]
        records.append(failure(f"b-{i:04}", fixed, *commands))
    if case != "empty":
        for i in range(n):
            extra = [] if i == 0 and case != "miss" else [f"run extra-{i}"]
            if case == "overlap":
                extra.append("run left" if i % 2 else "run right")
            records.append({"ticket": f"p-{i:04}", "history": [event("pass", "run root", *extra)]})
    return records


def policy(module, arm):
    """Counterfactuals use the pinned comparison rule, one pass scan per peer tried."""
    original = module._evidence

    def select(statuses, commands, focus=None):
        if focus is None or set(statuses.values()) <= {"later_pass", "pass_only"}:
            return original(statuses, commands, focus)
        groups = defaultdict(list)
        for key in sorted(statuses):
            groups[statuses[key]].append(key)
        opened = groups["still_failing"] + groups["unknown"]
        fixed, passing = groups["later_pass"], groups["pass_only"]
        preferred = opened if focus in fixed else fixed + opened
        peers = [key for key in preferred if key != focus]
        peer, comparison = peers[0], None
        if passing:
            for other in sorted(peers) if arm == "first" else peers:
                comparison = module._comparison([focus, other], passing, commands)
                if comparison is not None:
                    peer = other
                    break
        return {"failed_tickets": len(opened) + len(fixed), "unknown": len(groups["unknown"]),
                "later_pass": len(fixed), "still_failing": len(groups["still_failing"]),
                "pass_only": len(passing), "examples": [focus, peer], "comparison": comparison, "cost": None}

    return select


def child(arm, preflight):
    sys.path.insert(0, str(Path("plugins/factory").resolve()))
    from factory_cli import improve

    assert Path(improve.__file__).resolve() == Path(SOURCE).resolve()
    if arm in ("first", "contrast"):
        improve._evidence = policy(improve, arm)
    improve.intent.read_entries = lambda _: []
    improve.runs.list_runs = lambda _: records
    args = argparse.Namespace(ticket="a", brief=True, trial=False)
    records = inventory("easy", 64)
    improve._command(args, None)
    outcomes, costs = {}, {}
    for case, n in CASES:
        key = f"{case}-{n}"
        records = inventory(case, n)
        args.ticket = None if case == "global" else "a"
        gc.collect()
        wall, cpu = time.perf_counter_ns(), time.process_time_ns()
        result = improve._command(args, None)
        delta = [time.process_time_ns() - cpu, time.perf_counter_ns() - wall]
        if not preflight:
            costs[key] = delta
        raw = json.dumps(result, sort_keys=True, separators=(",", ":")).encode()
        lead, = result["recommendations"]
        evidence = lead["evidence"]
        assert result["read_only"] and result["runs_examined"] == len(records)
        assert lead["check"] == "build" and evidence["failed_tickets"] == n + 1
        assert evidence["cost"] is None and b"run " not in raw
        outcomes[key] = {"pair": evidence["examples"], "pass": evidence["comparison"],
                         "bytes": len(raw), "sha256": digest(raw)}
    return {"outcomes": outcomes, "cost_ns": costs}


def evaluate(roots):
    baseline, *candidate = map(Path, roots)
    def source(root):
        return digest((root / SOURCE).read_bytes())

    assert source(baseline) == EXPECTED
    started = utc()
    arms = {arm: candidate[0] if arm == "candidate" else baseline
            for arm in (ARMS if candidate else ARMS[:1])}
    hashes = {arm: source(root) for arm, root in arms.items()}
    outcomes, samples = {}, []
    for block, order in enumerate(ORDER if candidate else ("0",)):
        for idx in order:
            arm = ARMS[int(idx)]
            seed = 41 + block
            argv = [sys.executable, "-B", "-S", str(Path(__file__).resolve()), "--child", arm]
            if not candidate:
                argv.append("--preflight")
            raw = subprocess.check_output(argv, cwd=arms[arm], env=dict(os.environ, PYTHONHASHSEED=str(seed)),
                                          timeout=12)
            row = json.loads(raw)
            assert outcomes.setdefault(arm, row["outcomes"]) == row["outcomes"]
            if candidate:
                samples.append({"seed": seed, "arm": arm, "cost_ns": row["cost_ns"]})
    assert {arm: source(root) for arm, root in arms.items()} == hashes
    return {"schema": 1, "baseline": BASE, "python": sys.version.split()[0], "source": hashes,
            "benchmark": digest(Path(__file__).read_bytes()), "started": started, "ended": utc(),
            "outcomes": outcomes, "cost_fields": ["process_cpu_ns", "wall_ns"], "samples": samples}


if __name__ == "__main__":
    if sys.argv[1:2] == ["--child"]:
        output = child(sys.argv[2], "--preflight" in sys.argv)
    elif len(sys.argv) in (2, 3):
        output = evaluate(sys.argv[1:])
    else:
        raise SystemExit("usage: python3 benchmark.py BASE [CANDIDATE]")
    print(json.dumps(output, indent=2, sort_keys=True))
