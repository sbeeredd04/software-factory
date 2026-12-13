#!/usr/bin/env python3
"""Website-bench runner (WEB-SCALE, HYPOTHESIS.md): one trial per (arm, scope, seed), six rounds each.

    python3 bench/website/run_website.py --arms baseline factory --scope core --seeds 1 2 3
    python3 bench/website/run_website.py --resume bench/results/website-<stamp>
    python3 bench/website/run_website.py --dry-run --seeds 0     # no model: a reference-copying agent

Each round runs in a fresh container from --image (web_machine.DockerMachine); sessions are claude -p
runs through bench/run.py's run_agent (model forcing, caps, the arm's entry prefix); grading runs in a
separate --network none container (web_grade.DockerGrader); the director answers from answers.toml
through the model judge in one sidecar (simjudge, three votes). Rows go to <run dir>/rows.jsonl: one per
round, one per trial. --resume reruns every trial in a run folder that is not done, from its saved state;
a trial held at the usage-limit pause allowance continues there. Only the director starts a real run;
this file never runs a model CLI on the host.
"""
from __future__ import annotations

import argparse
import copy
import json
import os
import random
import shlex
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent / "backlog"))

import web_director as D  # noqa: E402
import web_grade as G  # noqa: E402
import web_layout as L  # noqa: E402
from backlog_pause import Pauser  # noqa: E402
from run_backlog import BR, limit_evidence  # noqa: E402
from web_machine import DockerMachine  # noqa: E402
from web_trial import Trial, run_trial  # noqa: E402

import armsetup  # noqa: E402  (on sys.path once bench/run.py is loaded)
import simjudge  # noqa: E402

NO_TURN_CAP = 100000  # run_agent always passes --max-turns; the design has no turn cap (section 6)
FACTORY_CHECK = "./test"


def reference_agent(machine, sealed: Path, features: dict):
    """The dry-run agent: copies the reference over /work, claims every released section, commits on
    main. Never used in a real trial; the reference never enters an arm's machine."""
    def agent(label: str, prompt: str, usd: float, wall: float) -> dict:
        round_no = int(label.split("-")[0][1:])
        ref = machine.place(sealed / "reference", "/bench/reference")
        claims = json.dumps(L.released_sections(features, round_no), ensure_ascii=False)
        script = (f"set -e; cp -a {ref}/. . && printf %s {shlex.quote(claims)} > {L.CLAIMS_FILE} && git add -A && "
                  f"(git diff --cached --quiet || git commit -qm 'reference round {round_no}')")
        got = machine.run(script)
        return {"exit_code": got.returncode, "subtype": "success", "is_error": got.returncode != 0,
                "cost_usd": 0.0, "num_turns": 0, "wall_seconds": 1.0, "models": [], "escalated": False}
    return agent


def claude_agent(machine, arm: str, opts: argparse.Namespace, raw_dir: Path, trial_id: str):
    """One claude -p session in the round's container with what is left of the round's caps."""
    def agent(label: str, prompt: str, usd: float, wall: float) -> dict:
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "prompt.md"
            path.write_text(prompt + "\n")
            per = copy.copy(opts)
            per.max_budget_usd, per.timeout = round(usd, 2), max(1, int(wall))
            ran = BR.run_agent(machine.name, arm, Path(tmp), per, raw_dir, f"{trial_id}-{label}", path)
        ran.pop("_reply", None)
        ran.pop("_asked", None)
        ran.update(limit_evidence(raw_dir, f"{trial_id}-{label}"))
        return ran
    return agent


def model_judge(judge: simjudge.Judge):
    def call(reqs: list[dict], message: str) -> list[str]:
        return judge(reqs, message)["asked"]
    return call


def build_trial(arm: str, scope: L.Scope, seed: int, opts, run_dir: Path, judge) -> Trial:
    trial_id = f"web-{arm}-{scope.name}-s{seed}"
    out = run_dir / trial_id
    features = L.load_features(scope.sealed)
    machine = DockerMachine(BR, f"{trial_id}-{run_dir.name}".lower(), opts.image, opts.model, arm, out / "machine",
                            auth=not opts.dry_run,
                            setup=lambda name, a: armsetup.arm_setup(name, a, factory_check=FACTORY_CHECK),
                            restore_arm=armsetup.arm_restore)
    agent = (reference_agent(machine, scope.sealed, features) if opts.dry_run
             else claude_agent(machine, arm, opts, run_dir / "raw", trial_id))
    pauser = Pauser(opts.max_pause_hours * 3600.0, note=lambda text: print(f"{trial_id}: {text}", file=sys.stderr))
    return Trial(trial_id, arm, scope, seed, L.caps_for(scope, opts.cap_scale), machine, agent,
                 G.DockerGrader(scope.sealed, opts.image, opts.grade_jobs), D.Director(L.load_answers(scope.sealed), judge),
                 pauser, out, grade_passes=opts.grade_passes, claim_points=opts.claim_points)


def plan(arms: list[str], seeds: list[int]) -> list[tuple[str, int]]:
    """Blocks in seed order; within a block the arms in an order drawn from the seed."""
    out = []
    for seed in seeds:
        block = list(arms)
        random.Random(seed).shuffle(block)
        out += [(arm, seed) for arm in block]
    return out


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--arms", nargs="*", choices=BR.ARMS, default=["baseline"])
    ap.add_argument("--scope", choices=sorted(L.SCOPES), default="core")
    ap.add_argument("--seeds", nargs="*", type=int, default=[1])
    ap.add_argument("--resume", type=Path, help="a run folder from an earlier invocation")
    ap.add_argument("--image", default="localhost/factory-bench:dev")
    ap.add_argument("--model", default=BR.DEFAULT_MODEL, help="session, subagent and judge model for every arm")
    ap.add_argument("--cap-scale", type=float, default=1.0, help="1.5 for the gate's one cap raise")
    ap.add_argument("--max-pause-hours", type=float, default=24.0,
                    help="usage-limit pauses summed per trial; past it the trial holds for --resume")
    ap.add_argument("--grade-passes", type=int, default=G.PASSES)
    ap.add_argument("--grade-jobs", type=int, default=4, help="parallel suite shards inside the grader container")
    ap.add_argument("--no-claim-points", dest="claim_points", action="store_false")
    ap.add_argument("--jobs", type=int, default=1, help="trials at once (at most 4 containers, section 6)")
    ap.add_argument("--dry-run", action="store_true", help="baseline only, no auth, the reference-copying agent")
    opts = ap.parse_args(argv)
    opts.unattended, opts.attended, opts.open_bash, opts.max_turns = True, False, True, NO_TURN_CAP
    opts.jobs = min(max(1, opts.jobs), 4)
    return opts


def preflight(opts, scope: L.Scope) -> None:
    if not (scope.sealed / "features.toml").is_file():
        raise BR.BenchError(f"scope {scope.name}: no sealed annex at {scope.sealed}")
    BR.must(BR.sh(["docker", "image", "inspect", opts.image]), f"image {opts.image} (build it first)")
    if opts.dry_run:
        if opts.arms != ["baseline"]:
            raise BR.BenchError("--dry-run runs the baseline arm only")
        return
    BR.check_marketplace()
    if not BR.auth_vars(os.environ):
        BR.load_dotenv_auth(BR.ROOT / ".env", os.environ)
    if not BR.auth_vars(os.environ):
        raise BR.BenchError(f"set one of {BR.AUTH_ENV} in the shell that runs the bench")
    note = BR.arm_preflight(opts.arms)
    if note:
        raise BR.BenchError(note)


def main(argv: list[str]) -> int:
    opts = parse_args(argv)
    if opts.resume:
        run_dir = opts.resume.resolve()
        saved = json.loads((run_dir / "run.json").read_text())
        for key in ("arms", "scope", "seeds", "image", "model", "cap_scale", "dry_run", "grade_passes"):
            setattr(opts, key, saved[key])
    else:
        run_dir = BR.RESULTS / f"website-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
    scope = L.SCOPES[opts.scope]
    try:
        preflight(opts, scope)
    except (BR.BenchError, OSError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    (run_dir / "raw").mkdir(parents=True, exist_ok=True)
    if not opts.resume:
        keep = {k: getattr(opts, k) for k in ("arms", "scope", "seeds", "image", "model", "cap_scale", "dry_run",
                                              "grade_passes", "max_pause_hours")}
        (run_dir / "run.json").write_text(json.dumps({"schema": "website-run/1", **keep}, indent=2, sort_keys=True) + "\n")
    lock = threading.Lock()
    with ExitStack() as stack:
        if opts.dry_run:
            judge = D.section_judge
        else:
            box = stack.enter_context(simjudge.Sidecar(opts.image, run_dir.name.lower(), opts.model))
            judge = model_judge(simjudge.Judge(box.call, opts.model))

        def one(item: tuple[str, int]) -> str:
            arm, seed = item
            trial = build_trial(arm, scope, seed, opts, run_dir, judge)

            def emit(row: dict) -> None:
                with lock, (run_dir / "rows.jsonl").open("a") as fh:
                    fh.write(json.dumps(row, sort_keys=True) + "\n")
                print(f"{trial.trial_id} round {row['round']}: y_all {row.get('y_all')}, regressions "
                      f"{row.get('regressions')}, cost {row.get('cost_usd')}" if "round" in row else
                      f"{trial.trial_id} end: correct at claim {row.get('correct_at_claim')}, "
                      f"cost {row.get('cost_usd')}", file=sys.stderr)
            trial.on_row = emit
            try:
                return f"{trial.trial_id}: {run_trial(trial)}"
            except (BR.BenchError, RuntimeError, OSError, ValueError) as exc:
                return f"{trial.trial_id}: error {exc} (state kept; --resume continues)"

        with ThreadPoolExecutor(max_workers=opts.jobs) as pool:
            for line in pool.map(one, plan(opts.arms, opts.seeds)):
                print(line, file=sys.stderr)
    print(f"rows in {run_dir / 'rows.jsonl'}", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
