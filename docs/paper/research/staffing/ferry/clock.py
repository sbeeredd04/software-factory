#!/usr/bin/env python3
"""Local study clock. Use watch JOB SECONDS or record JOB STAGE [-- COMMAND ...]."""
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time

NS = 1_000_000_000
VERDICTS = ("pass", "fail", "flaky", "environment", "mismatch")
PHASES = ("ground", "intake", "plan", "build", "verify", "integrate", "report", "done", "parked", "closed")
RESULTS = ("pass", "fail", "skipped", "error", "inconclusive")


def revision(job):
    try:
        proc = subprocess.run(["git", "rev-parse", "--verify", "HEAD"], cwd=job / "repo",
                              capture_output=True, stdin=subprocess.DEVNULL, timeout=1)
    except (OSError, subprocess.TimeoutExpired):
        return None
    sha = proc.stdout.strip()
    if proc.returncode == 0 and re.fullmatch(rb"[0-9a-f]{40}([0-9a-f]{24})?", sha):
        return sha.decode("ascii")
    return None


def watch(job, limit):
    if limit <= 0 or not (job / "repo" / ".git").exists():
        raise SystemExit("Need a positive limit and a Git checkout.")
    if any((job / name).exists() for name in ("finished", "commands.jsonl", "clock.json")):
        raise SystemExit("Need a fresh job.")
    epoch = time.monotonic_ns()
    # Publish the complete anchor at once. A second watcher cannot replace it.
    tmp = job / f".epoch-{os.getpid()}"
    tmp.write_text(f"{epoch} {limit}\n")
    try:
        os.link(tmp, job / "epoch")
    finally:
        tmp.unlink()
    heads = []
    last = gap = 0.0
    ended = "deadline"
    deadline = epoch + limit * NS
    while time.monotonic_ns() < deadline:
        # If workers have finished, take one last sample after seeing the marker.
        finished = (job / "finished").exists()
        head = revision(job)
        now = time.monotonic_ns()
        if now > deadline:
            break
        if head:
            elapsed = (now - epoch) / NS
            gap = max(gap, elapsed - last)
            last = elapsed
            if not heads or heads[-1]["head"] != head:
                heads.append(dict(head=head, time=elapsed))
            if finished:
                ended = "finished"
                break
        time.sleep(max(0, min(0.15, (deadline - now) / NS)))
    if ended == "deadline":
        gap = max(gap, limit - last)
    data = dict(schema=1, limit=limit, heads=heads, last_sample=last, max_gap=gap, ended=ended)
    tmp = job / ".clock.tmp"
    tmp.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")
    tmp.replace(job / "clock.json")


def outcomes(raw):
    """Keep only enumerated Factory results. Raw worker output stays off disk."""
    try:
        data = json.loads(raw)
    except (ValueError, RecursionError):
        data = None
    if not isinstance(data, dict):
        data = {}
    verdict, phase = data.get("verdict"), data.get("phase")
    checks = {"suite": [], "test": []}
    evidence = data.get("evidence")
    if isinstance(evidence, list):
        for item in evidence:
            if isinstance(item, dict) and item.get("check") in ("suite", "test") and item.get("result") in RESULTS:
                checks[item["check"]].append(item["result"])
    return dict(verdict=verdict if verdict in VERDICTS else None,
                phase=phase if phase in PHASES else None, **checks)


def execute(command):
    raw = bytearray()
    try:
        proc = subprocess.Popen(command, stdout=subprocess.PIPE)
    except OSError as exc:
        print("Could not start command.", file=sys.stderr)
        return (127 if isinstance(exc, FileNotFoundError) else 126), raw
    # Inherit stdin and stderr. Forward stdout as bytes, including prompts without a newline.
    with proc:
        while chunk := proc.stdout.read1(65536):
            raw.extend(chunk)
            try:
                sys.stdout.buffer.write(chunk)
                sys.stdout.buffer.flush()
            except BrokenPipeError:
                with open(os.devnull, "wb") as sink:
                    os.dup2(sink.fileno(), sys.stdout.fileno())
    status = proc.returncode
    return (128 - status if status < 0 else status), raw


def record(job, stage, *args):
    if not re.fullmatch(r"[a-z][a-z0-9_.-]{0,47}", stage) or (args and (args[0] != "--" or len(args) < 2)):
        raise SystemExit(__doc__)
    epoch, limit = map(int, (job / "epoch").read_text().split())
    before = revision(job)
    closed = (job / "finished").exists()
    start = time.monotonic_ns() - epoch
    blocked = closed or not 0 <= start < limit * NS
    if blocked:
        print("Job closed. No command started.", file=sys.stderr)
        status, raw = 124, b""
    elif args:
        status, raw = execute(args[1:])
    else:
        status, raw = 0, b""
    end = time.monotonic_ns() - epoch
    after = revision(job) if args and not blocked else before
    row = dict(schema=1, stage=stage, start=start / NS, end=end / NS, status=status,
               before=before, after=after, blocked=blocked,
               in_budget=not blocked and end <= limit * NS, **outcomes(raw))
    # One append per call, also when several wrappers finish at the same time.
    with (job / "commands.jsonl").open("ab", buffering=0) as log:
        log.write((json.dumps(row, sort_keys=True) + "\n").encode("ascii"))
    if stage == "finished" and not blocked:
        (job / "finished").touch()
    return status


if __name__ == "__main__":
    # Older macOS Pythons can have a different monotonic origin for each process.
    if sys.version_info < (3, 11):
        raise SystemExit("Use Python 3.11 or newer.")
    if len(sys.argv) == 4 and sys.argv[1] == "watch":
        watch(Path(sys.argv[2]), int(sys.argv[3]))
    elif len(sys.argv) >= 4 and sys.argv[1] == "record":
        raise SystemExit(record(Path(sys.argv[2]), *sys.argv[3:]))
    else:
        raise SystemExit(__doc__)
