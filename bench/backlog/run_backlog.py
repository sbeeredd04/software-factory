#!/usr/bin/env python3
"""Backlog-autonomy runner: one unattended trial per (backlog, arm, trial), one container each.

    python3 bench/backlog/run_backlog.py --backlog bench/backlog/B1 --arms baseline --trials 3

Reuses bench/run.py for the container, the arm setup, the auth and run_agent (model forcing and
the per-run caps), and runs the session loop of backlog_session.py inside the container. Each
session's /work is copied out to bench/results/<stamp>/<trial>/s<k> (with .git, for later
regrading); the hidden tests enter the container only while a checkpoint is graded. Rows go to
bench/results/backlog-<stamp>.jsonl; score the gate with backlog_gate.py. Only the director starts a
real run; this file never runs a model CLI on the host.

Usage limits (backlog_pause.py): a session the account's usage limit stopped is not counted and spends
no cap. The trial sleeps until the stated reset plus 2 minutes, or 10 minutes when no reset time can
be read, then runs session k again as a fresh session with the continuation prompt; a retry's raw
files are <trial>-s<k>-try<n>. --max-pause-hours (default 24) is summed over the trial: a wait past it
stops the trial, void, with stop reason usage_limit. The container stays up through a pause, so the
host and Docker must too.

Caps. By default each backlog gets the caps of the SCALE pre-registration (lab/experiments/scale/
HYPOTHESIS.md section 3) for its ticket count N: sessions max(6, N / 8), USD max(60, 0.6 N), summed
session wall max(6 h, 3 min x N). Up to N = 80 these are B1's design caps (6 sessions, 60 USD, 6 h).
--max-sessions, --max-usd and --max-wall-hours override them, the same for every arm; a void trial
is rerun once at --cap-scale 1.5. A SCALE backlog (director.toml present) also stops after three
sessions in a row with no new claim and no new commit on the graded branch, and gets
bench/scale/PROMPT.md instead of bench/backlog/PROMPT.md. Keep the pause allowance at about twice
the wall cap for a subscription token's 5-hour windows (12.8 h of wall at N = 256: about 26 h).
"""
from __future__ import annotations

import argparse
import copy
import importlib.util
import json
import os
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

from backlog_layout import CONTINUATION, PROMPT, stage_agent_repo, ticket_ids  # noqa: E402
from backlog_pause import Pauser  # noqa: E402
from backlog_scale import is_scale  # noqa: E402
from backlog_session import Caps, run_backlog  # noqa: E402


def _load_bench():
    """bench/run.py under its own module name, so it never shadows anything called run."""
    spec = importlib.util.spec_from_file_location("bench_run", HERE.parent / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BR = _load_bench()


SCALE_PROMPT = HERE.parent / "scale" / "PROMPT.md"


def prompts(dest: Path, backlog: Path | None = None) -> tuple[Path, Path]:
    """The first session's prompt and every later one's: the same text plus CONTINUATION. A SCALE
    backlog gets bench/scale/PROMPT.md."""
    body = (SCALE_PROMPT if backlog is not None and is_scale(backlog) else PROMPT).read_text().strip()
    first, later = dest / "first.md", dest / "continue.md"
    first.write_text(body + "\n")
    later.write_text(f"{body}\n\n{CONTINUATION}\n")
    return first, later


def init_work(name: str, backlog: Path) -> str:
    """/work from repo/ plus BACKLOG.md and tickets/, committed on main. Returns the base sha."""
    with tempfile.TemporaryDirectory() as tmp:
        BR.copy_in(name, stage_agent_repo(backlog, Path(tmp) / "repo"), "/work")
    BR.must(BR.dexec(name, "git init -q && git symbolic-ref HEAD refs/heads/main && git add -A && git commit -qm base"),
            "git init")
    return BR.must(BR.dexec(name, "git rev-parse HEAD"), "base sha").stdout.strip()


def caps_of(opts: argparse.Namespace, backlog: Path | None = None) -> Caps:
    """The caps for N tickets (Caps.for_n; B1's defaults without a backlog), each overridden by its
    flag when given, then scaled."""
    base = Caps() if backlog is None else Caps.for_n(len(ticket_ids(backlog)), stall=is_scale(backlog))
    return Caps(opts.max_sessions if opts.max_sessions is not None else base.max_sessions,
                opts.max_usd if opts.max_usd is not None else base.max_usd,
                opts.max_wall_hours * 3600.0 if opts.max_wall_hours is not None else base.max_wall_seconds,
                stall_after=base.stall_after).scaled(opts.cap_scale)


def limit_evidence(raw_dir: Path, label: str) -> dict:
    """What run_agent leaves on disk but does not return, for backlog_pause.limit_message: the result
    object's api_error, the stderr tail, and the stdout tail when stdout held no result object. Only
    the fields that have a value."""
    out_path, err_path = raw_dir / f"{label}.json", raw_dir / f"{label}.stderr.txt"
    stdout = out_path.read_text(errors="replace") if out_path.exists() else ""
    data = BR.parse_result(stdout)
    got = {"api_error": data.get("api_error"),
           "stderr_tail": err_path.read_text(errors="replace")[-2000:] if err_path.exists() else "",
           "stdout_tail": "" if data else stdout[-2000:]}
    return {key: value for key, value in got.items() if value}


def session_agent(run_agent, name: str, arm: str, backlog: Path, opts: argparse.Namespace, raw_dir: Path,
                  trial_id: str, first: Path, later: Path):
    """The agent callable for run_backlog: session k runs with what is left of the trial caps (a
    copy of opts, so the caller's stays as it is). Only the trial's first attempt gets the first
    prompt; every later one, a retry of session k after a usage-limit pause included, gets the
    continuation prompt, since a stopped attempt may have left work in the tree."""
    tries: dict[int, int] = {}

    def agent(k: int, usd_left: float, wall_left: float) -> dict:
        tries[k] = tries.get(k, 0) + 1
        label = f"{trial_id}-s{k}" + (f"-try{tries[k]}" if tries[k] > 1 else "")
        per = copy.copy(opts)
        per.max_budget_usd, per.timeout = round(usd_left, 2), max(1, int(wall_left))
        ran = run_agent(name, arm, backlog, per, raw_dir, label, first if (k, tries[k]) == (1, 1) else later)
        ran.pop("_reply", None)
        ran.pop("_asked", None)
        ran.update(limit_evidence(raw_dir, label))
        return ran
    return agent


def run_trial(backlog: Path, arm: str, trial: int, opts: argparse.Namespace, stamp: str, raw_dir: Path) -> dict:
    trial_id = f"backlog-{arm}-{backlog.name}-{trial}-{stamp}"
    name = f"bench-{trial_id}"
    row: dict = {"mode": "backlog", "backlog": backlog.name, "arm": arm, "trial": trial, "image": opts.image,
                 "model": opts.model, "unattended": True}
    try:
        row["auth_env"] = BR.start_container(opts.image, name, with_auth=True, model=opts.model, unattended=True)
        if not row["auth_env"]:
            raise BR.BenchError(f"set one of {BR.AUTH_ENV} on the host")
        base = init_work(name, backlog)
        BR.must(BR.dexec(name, BR.TRUST_SCRIPT), "trust /work")
        setup = BR.arm_setup(name, arm)
        if setup is not None:
            row["setup"] = setup
        setup_ok = True if setup is None else setup.get("plugins_ok", False)
        with tempfile.TemporaryDirectory() as tmp:
            first, later = prompts(Path(tmp), backlog)
            agent = session_agent(BR.run_agent, name, arm, backlog, opts, raw_dir, trial_id, first, later)

            def snapshot(k: int) -> None:
                dest = raw_dir / trial_id / f"s{k}"
                dest.parent.mkdir(parents=True, exist_ok=True)
                BR.must(BR.sh(["docker", "cp", f"{name}:/work", str(dest)], timeout=600), f"snapshot s{k}")

            pauser = Pauser(opts.max_pause_hours * 3600.0,
                            note=lambda text: print(f"{trial_id}: {text}", file=sys.stderr, flush=True))
            caps = caps_of(opts, backlog)
            row.update(run_backlog(BR.DockerBox(name), backlog, agent, caps, "/work", snapshot, pauser))
        row["valid"] = setup_ok and row["valid"]
        diff = BR.dexec(name, f"git add -N . && git diff {base} -- . ':(exclude).factory' ':(exclude).claude'")
        (raw_dir / f"{trial_id}.diff").write_text(diff.stdout)
        (raw_dir / f"{trial_id}.transcript.jsonl").write_text(BR.dexec(name, BR.TRANSCRIPT_SCRIPT).stdout)
    except (BR.BenchError, subprocess.TimeoutExpired, subprocess.CalledProcessError, RuntimeError, OSError) as exc:
        row.update(error=str(exc), valid=False)
    finally:
        BR.sh(["docker", "rm", "-f", name])
    return row


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--backlog", nargs="+", type=Path, required=True, help="backlog folders, e.g. bench/backlog/B1")
    ap.add_argument("--arms", nargs="*", choices=BR.ARMS, default=["baseline"])
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--image", default="localhost/factory-bench:dev")
    ap.add_argument("--model", default=BR.DEFAULT_MODEL, help="session and forced subagent model for every arm")
    ap.add_argument("--max-sessions", type=int, default=None, help="default max(6, N / 8)")
    ap.add_argument("--max-usd", type=float, default=None, help="summed over a trial's sessions; default max(60, 0.6 N)")
    ap.add_argument("--max-wall-hours", type=float, default=None,
                    help="summed session wall time per trial; default max(6, 0.05 N)")
    ap.add_argument("--cap-scale", type=float, default=1.0, help="1.5 for the one rerun of a void trial")
    ap.add_argument("--max-pause-hours", type=float, default=24.0,
                    help="usage-limit pauses summed per trial; past it the trial is void (stop usage_limit)")
    ap.add_argument("--max-turns", type=int, default=400, help="per session, the same for every arm")
    ap.add_argument("--no-open-bash", dest="open_bash", action="store_false",
                    help="only bench/run.py's shared tool list; by default every arm may run any Bash command "
                         "(branches, migrations) in its disposable container")
    ap.add_argument("--jobs", type=int, default=1, help="trials run at once, one container each")
    opts = ap.parse_args(argv)
    opts.dry_run, opts.unattended, opts.attended = False, True, False
    opts.max_budget_usd = opts.max_usd if opts.max_usd is not None else 60.0
    opts.timeout = int((opts.max_wall_hours if opts.max_wall_hours is not None else 6.0) * 3600)
    return opts


def preflight(opts: argparse.Namespace) -> None:
    for backlog in opts.backlog:
        ticket_ids(backlog)  # raises on a bad layout before any container starts
    BR.check_marketplace()
    BR.must(BR.sh(["docker", "image", "inspect", opts.image]), f"image {opts.image} (build it first)")
    if not BR.auth_vars(os.environ):
        BR.load_dotenv_auth(BR.ROOT / ".env", os.environ)
    if not BR.auth_vars(os.environ):
        raise BR.BenchError(f"set one of {BR.AUTH_ENV} in the shell that runs the bench")
    note = BR.arm_preflight(opts.arms)
    if note:
        raise BR.BenchError(note)


def main(argv: list[str]) -> int:
    opts = parse_args(argv)
    try:
        preflight(opts)
    except (BR.BenchError, ValueError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    raw_dir = BR.RESULTS / stamp
    raw_dir.mkdir(parents=True)
    out = BR.RESULTS / f"backlog-{stamp}.jsonl"
    plan = [(b.resolve(), arm, n) for b in opts.backlog for arm in opts.arms for n in range(1, opts.trials + 1)]
    lock = threading.Lock()
    with out.open("w") as fh:
        def one(item: tuple) -> None:
            backlog, arm, trial = item
            print(f"running {backlog.name} {arm} {trial}", file=sys.stderr)
            row = run_trial(backlog, arm, trial, opts, stamp, raw_dir)
            with lock:
                fh.write(json.dumps(row) + "\n")
                fh.flush()
                print(f"{backlog.name} {arm} {trial}: stop {row.get('stop_reason')}, passing "
                      f"{row.get('passing_final')}/{row.get('n_tickets')}, regressions {row.get('regressions')}, "
                      f"valid {row.get('valid')}, void {row.get('void')}, pauses {row.get('pause_count')} "
                      f"({row.get('pause_seconds')} s)", file=sys.stderr)

        with ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as pool:
            list(pool.map(one, plan))
    print(f"wrote {out}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
