#!/usr/bin/env python3
"""Small A/B benchmark: Claude Code alone versus Claude Code with Software Factory.

Each trial runs in a fresh Docker container. Standard library only. See README.md.
The container helpers, arm setup, grading and tables live in bench/mini/runner/.
"""
from __future__ import annotations

import argparse
import json
import os
import re
import shlex
import subprocess
import sys
import tempfile
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from contextlib import ExitStack
from datetime import datetime, timezone
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
TASKS = BENCH / "tasks"
RESULTS = BENCH / "results"
# Every arm runs this model, and every subagent is forced onto it, so no arm escalates to a
# larger model (pstack's own agent file names Opus). code.claude.com/docs/en/sub-agents
DEFAULT_MODEL = "claude-sonnet-5-5"
LARGER_MODELS = ("opus", "fable")
if str(BENCH / "mini" / "runner") not in sys.path:
    sys.path.insert(0, str(BENCH / "mini" / "runner"))

import assumptions as ASSUME  # noqa: E402
import minitasks as MINI  # noqa: E402
import simjudge as SIMJUDGE  # noqa: E402
import simuser as SIMUSER  # noqa: E402
from armsetup import (  # noqa: E402,F401  (claude_cli is re-exported for the tests)
    POCOCK, PSTACK, TRUST_SCRIPT, arm_preflight, arm_prompt, arm_setup, check_marketplace, claude_cli,
    factory_setup,
)
from dockerbox import (  # noqa: E402,F401
    AUTH_ENV, BenchError, DockerBox, auth_vars, copy_in, dexec, load_dotenv_auth, must, sh,
)
from summary import ARMS, denied_calls, parse_result, pytest_counts, summarize  # noqa: E402,F401

# Both arms get exactly these tools pre-approved. The factory arm also gets the allow rules
# its own setup merges into .claude/settings.json; that difference is part of what we measure.
SHARED_TOOLS = (
    "Read", "Glob", "Grep", "Edit", "Write", "Skill", "Agent",
    "Bash(python3 -m pytest *)", "Bash(python3 -m pytest)", "Bash(python3 *)",
    "Bash(git status *)", "Bash(git status)", "Bash(git diff *)", "Bash(git diff)",
    "Bash(git log *)", "Bash(git add *)", "Bash(git commit *)",
)


def load_tasks(names: list[str] | None, tasks_dir: Path | None = None) -> list[Path]:
    found = MINI.find_tasks(tasks_dir or TASKS)
    if names:
        found = [p for p in found if p.name in names]
        missing = set(names) - {p.name for p in found}
        if missing:
            raise BenchError(f"unknown tasks: {sorted(missing)}")
    return found


def start_container(image: str, name: str, with_auth: bool, model: str = DEFAULT_MODEL,
                    unattended: bool = True) -> list[str]:
    """Start a container. Auth goes in by variable name only, so values never enter argv or logs.

    FACTORY_UNATTENDED=1 is set for both arms: the factory parks on a question instead of
    waiting, and the baseline never reads it. --attended leaves it unset, for runs where the
    simulated user answers questions (H26c)."""
    args, used = ["docker", "run", "-d", "--name", name] + (["--env", "FACTORY_UNATTENDED=1"] if unattended else []), []
    args += ["--env", f"CLAUDE_CODE_SUBAGENT_MODEL={model}", "--env", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1"]
    for var in auth_vars(os.environ) if with_auth else ():
        args += ["--env", var]
        used.append(var)
    must(sh(args + [image, "sleep", "infinity"]), "docker run")
    return used


def copy_agent_repo(name: str, task: Path, dest: str) -> None:
    """repo/ (plus SPEC.md for a build spec), never the task's hidden or reference files."""
    with tempfile.TemporaryDirectory() as tmp:
        copy_in(name, MINI.stage_agent_repo(task, Path(tmp) / "repo"), dest)


def init_repo(name: str, task: Path) -> None:
    copy_agent_repo(name, task, "/work")
    must(dexec(name, "git init -q && git add -A && git commit -qm base"), "git init")


def step_prompts(task: Path) -> list[Path]:
    """The first prompt, then a saga's follow-up requests steps/step2.md, step3.md, ... in order."""
    later = sorted(task.glob("steps/step*.md"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    return [task / "prompt.md", *later]


def run_agent(name: str, arm: str, task: Path, opts: argparse.Namespace, raw_dir: Path, trial_id: str,
              prompt_path: Path | None = None, resume: str | None = None, said: str | None = None) -> dict:
    """One claude -p run. With resume, said (the simulated user's reply) goes as is to that session."""
    if said is None:
        closing = ASSUME.UNATTENDED_SENTENCE if getattr(opts, "unattended", False) else SIMUSER.ASK_SENTENCE
        body = (prompt_path or task / "prompt.md").read_text().strip()
        prompt = arm_prompt(arm, SIMUSER.with_ask_sentence(task, body, closing))
    else:
        prompt = said
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "prompt.md").write_text(prompt + "\n")
        copy_in(name, Path(tmp), "/bench")
    flags = [
        "--output-format", "json", "--max-turns", str(opts.max_turns),
        "--permission-mode", "dontAsk", "--max-budget-usd", str(opts.max_budget_usd),
    ]
    flags += ["--model", opts.model, *(["--resume", resume] if resume else [])]
    flags += ["--allowedTools", *SHARED_TOOLS, *(["Bash"] if opts.open_bash else [])]
    script = (
        f"timeout --signal=INT --kill-after=30 {opts.timeout} "
        f'claude -p "$(cat /bench/prompt.md)" {" ".join(shlex.quote(f) for f in flags)}'
    )
    if opts.dry_run:
        raise BenchError("claude must not run in a dry run")
    started = time.time()
    try:
        proc = dexec(name, script, timeout=opts.timeout + 90)
        stdout, stderr, code = proc.stdout, proc.stderr, proc.returncode
    except subprocess.TimeoutExpired as exc:
        stdout, stderr, code = str(exc.stdout or ""), "host timeout", 124
    (raw_dir / f"{trial_id}.json").write_text(stdout)
    (raw_dir / f"{trial_id}.stderr.txt").write_text(stderr[-8000:])
    data = parse_result(stdout)
    usage = data.get("usage") or {}
    text = str(data.get("result") or "")
    models = sorted((data.get("modelUsage") or {}).keys())
    return {
        "models": models,
        "escalated": any(big in m for m in models for big in LARGER_MODELS if big not in opts.model),
        "exit_code": code,
        "wall_seconds": round(time.time() - started, 1),
        "subtype": data.get("subtype"),
        "is_error": data.get("is_error"),
        "cost_usd": data.get("total_cost_usd"),
        "num_turns": data.get("num_turns"),
        "duration_ms": data.get("duration_ms"),
        "input_tokens": usage.get("input_tokens"),
        "output_tokens": usage.get("output_tokens"),
        "cache_read_tokens": usage.get("cache_read_input_tokens"),
        "permission_denials": len(data.get("permission_denials") or []),
        "denied": denied_calls(data),
        "asked_question": "?" in text,
        "result_tail": text[-500:],
        "session_id": data.get("session_id"),
        "_reply": text,  # the whole final message, for the task grader; not stored in the row
        "_asked": SIMUSER.denied_questions(data),
    }


def grade(name: str, task: Path, base: str, upto: int | None = None, level: str | None = None,
          reply: str = "") -> dict:
    """Copy the hidden tests (the level's own, if any) and the task's grade.py in only now, run
    them against the working tree, then remove them so a later saga step never sees them.
    Only python3 is on PATH while grading: an implementation that shells out to git or node
    (the oracles some hidden tests were generated from) fails instead of passing."""
    copy_agent_repo(name, task, "/orig")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "slop.py").write_text((BENCH / "slop.py").read_text())
        copy_in(name, Path(tmp), "/bench")
    graded = MINI.grade_dir(DockerBox(name), task, "/work", level, reply, upto)
    visible = dexec(name, "python3 -m pytest -q -p no:cacheprovider tests", timeout=300)
    slop = dexec(name, "python3 /bench/slop.py /orig /work")
    if upto is not None:
        must(dexec(name, "rm -rf /grader /orig /gradescript", user="root"), "remove hidden tests")
    dexec(name, "git add -N .")  # count new untracked files in the diff too
    numstat = dexec(name, f"git diff --numstat {base} -- . ':(exclude).factory' ':(exclude).claude'")
    added = removed = 0
    for line in numstat.stdout.splitlines():
        a, r, _ = (line.split("\t") + ["", "", ""])[:3]
        added += int(a) if a.isdigit() else 0
        removed += int(r) if r.isdigit() else 0
    counts = pytest_counts(graded.get("hidden_tail", ""))
    return {
        "hidden_pass": graded.get("hidden_pass"),
        "hidden_passed": graded.get("hidden_passed", counts["passed"]),
        "hidden_total": graded.get("hidden_total", counts["passed"] + counts["failed"] + counts["error"]),
        "hidden_tail": graded.get("hidden_tail", ""),
        "task_pass": graded.get("task_pass"),
        **{k: graded[k] for k in ("grader", "grader_error", "coverage", "timed_out", "build", "hidden_failed")
           if k in graded},
        "visible_pass": visible.returncode == 0,
        "slop": parse_result(slop.stdout),
        "diff_added": added,
        "diff_removed": removed,
        "branch": dexec(name, "git branch --show-current").stdout.strip(),
        "worktrees": dexec(name, "git worktree list").stdout.strip(),
    }


def run_trial(task: Path, arm: str, trial: int, opts: argparse.Namespace, stamp: str, raw_dir: Path,
              level: str | None = None) -> dict:
    trial_id = f"{arm}-{task.name}{f'-{level}' if level else ''}-{trial}-{stamp}"
    name = f"bench-{trial_id}"
    row: dict = {"task": task.name, "level": level, "arm": arm, "trial": trial, "image": opts.image,
                 "model": opts.model, **SIMJUDGE.row_fields(opts)}
    if getattr(opts, "unattended", False):
        row["unattended"] = True
    try:
        judge = SIMJUDGE.for_trial(opts)
        row["auth_env"] = start_container(opts.image, name, with_auth=True, model=opts.model,
                                          unattended=not getattr(opts, "attended", False))
        if not row["auth_env"]:
            raise BenchError(f"set one of {AUTH_ENV} on the host")
        init_repo(name, task)
        must(dexec(name, TRUST_SCRIPT), "trust /work")
        setup = arm_setup(name, arm)
        if setup is not None:
            row["setup"] = setup
        row["valid"] = True if setup is None else setup.get("plugins_ok", False)
        base = must(dexec(name, "git rev-parse HEAD"), "base sha").stdout.strip()
        if MINI.is_build2(task):  # each session a fresh run in this container; see build2run.py
            agent = lambda sk: run_agent(name, arm, task, opts, raw_dir, f"{trial_id}-{sk}", MINI.BUILD2_PROMPT)
            valid = row["valid"]
            row.update(MINI.run_sessions(DockerBox(name), task, agent))
            row["valid"] = valid and row["valid"]
            diff = dexec(name, f"git add -N . && git diff {base} -- . ':(exclude).factory' ':(exclude).claude'")
            (raw_dir / f"{trial_id}.diff").write_text(diff.stdout)
            return row
        prompts = step_prompts(task)
        if len(prompts) > 1:
            row.update(run_saga(name, arm, task, opts, raw_dir, trial_id, base, prompts))
            return row
        ran = run_agent(name, arm, task, opts, raw_dir, trial_id, MINI.prompt_path(task, level))
        if SIMUSER.is_vague(task) and getattr(opts, "unattended", False):  # H40: no user; see assumptions.py
            row.update(ASSUME.row_fields(ran.get("_reply", ""), SIMUSER.requirements(task), ASSUME.for_judge(judge)))
        elif SIMUSER.is_vague(task):  # the simulated user answers questions; see simuser.py
            ran = SIMUSER.converse(ran, lambda k, sid, said: run_agent(
                name, arm, task, opts, raw_dir, f"{trial_id}-r{k}", resume=sid, said=said), task, level, judge)
        row.update({k: v for k, v in ran.items() if k != "_asked"})
        reply = row.pop("_reply", "")
        # A run that hit the turn, budget or wall cap shipped whatever it had: it is graded and
        # counts, so a heavier arm's caps show up as failures instead of vanishing. A crash with
        # no result object is a harness fault and does not count.
        row["capped"] = row["exit_code"] == 124 or str(row["subtype"] or "").startswith("error_max")
        clean = row["exit_code"] == 0 and row["subtype"] is not None and row["is_error"] is not True
        row["valid"] = row["valid"] and (clean or row["capped"])
        row["valid"] = row["valid"] and not row["escalated"]
        row.update(grade(name, task, base, level=level, reply=reply))
        row["valid"] = row["valid"] and "grader_error" not in row
        diff = dexec(name, f"git diff {base} -- . ':(exclude).factory' ':(exclude).claude'")
        (raw_dir / f"{trial_id}.diff").write_text(diff.stdout)
        # The session transcripts, for per-tool cost analysis (H27); the result JSON has totals only.
        (raw_dir / f"{trial_id}.transcript.jsonl").write_text(dexec(name, TRANSCRIPT_SCRIPT).stdout)
        if arm == "factory":  # the kernel's own record of phases and verify verdicts (H26)
            state = dexec(name, FACTORY_STATE_SCRIPT)
            (raw_dir / f"{trial_id}.factory-state.txt").write_text(state.stdout)
            row["factory_phases"] = factory_phases(state.stdout)
    except (BenchError, subprocess.TimeoutExpired, subprocess.CalledProcessError, RuntimeError, OSError) as exc:
        row["error"] = str(exc)
    finally:
        sh(["docker", "rm", "-f", name])
    return row


TRANSCRIPT_SCRIPT = "find \"$HOME/.claude/projects\" -name '*.jsonl' -print0 2>/dev/null | sort -z | xargs -0 -r cat; true"

FACTORY_STATE_SCRIPT = (    "cd /work 2>/dev/null && find .factory -name '*.json' -size -200k -not -path '*/node_modules/*' "
    "| sort | while read -r f; do echo \"== $f\"; cat \"$f\"; echo; done; true"
)


def factory_phases(dump: str) -> dict[str, str]:
    """Ticket id to the phase its run record ended in, read from FACTORY_STATE_SCRIPT output.

    Chunks start at a line `== <path>`; a record's own text may contain `== `, so split on lines."""
    phases: dict[str, str] = {}
    for chunk in re.split(r"^== ", dump, flags=re.MULTILINE)[1:]:
        path, _, body = chunk.partition("\n")
        if "/runs/" not in path:
            continue
        try:
            record = json.loads(body)
        except json.JSONDecodeError:
            continue
        if isinstance(record, dict) and isinstance(record.get("ticket"), str):
            phases[record["ticket"]] = str(record.get("phase"))
    return phases


SUMMED = ("cost_usd", "num_turns", "wall_seconds", "output_tokens", "permission_denials")


def run_saga(name: str, arm: str, task: Path, opts: argparse.Namespace, raw_dir: Path, trial_id: str,
             base: str, prompts: list[Path]) -> dict:
    """Each request in a fresh session on the same repository, graded cumulatively after each."""
    out: dict = {"steps": [], "valid": True, "capped": False, "models": [], "escalated": False}
    for k, prompt in enumerate(prompts, 1):
        ran = run_agent(name, arm, task, opts, raw_dir, f"{trial_id}-step{k}", prompt)
        capped = ran["exit_code"] == 124 or str(ran["subtype"] or "").startswith("error_max")
        clean = ran["exit_code"] == 0 and ran["subtype"] is not None and ran["is_error"] is not True
        graded = grade(name, task, base, upto=k)
        out["steps"].append({"step": k, "capped": capped, "clean": clean, "cost_usd": ran["cost_usd"],
                             "num_turns": ran["num_turns"], "hidden_passed": graded["hidden_passed"],
                             "hidden_total": graded["hidden_total"], "hidden_pass": graded["hidden_pass"]})
        out["valid"] = out["valid"] and (clean or capped)
        out["capped"] = out["capped"] or capped
        out["escalated"] = out["escalated"] or ran["escalated"]
        out["models"] = sorted(set(out["models"]) | set(ran["models"]))
        for key in SUMMED:
            out[key] = round((out.get(key) or 0) + (ran.get(key) or 0), 4)
        out.update({key: ran[key] for key in ("exit_code", "subtype", "is_error", "result_tail", "asked_question")})
        out.update({key: graded[key] for key in graded if key not in ("hidden_tail",)})
    out["valid"] = out["valid"] and not out["escalated"]
    out["steps_passed"] = sum(s["hidden_pass"] for s in out["steps"])
    diff = dexec(name, f"git diff {base} -- . ':(exclude).factory' ':(exclude).claude'")
    (raw_dir / f"{trial_id}.diff").write_text(diff.stdout)
    return out


def dry_run_task(task: Path, opts: argparse.Namespace, stamp: str, level: str | None = None) -> dict:
    """Set up the repo and the factory arm without claude, then check the graders: the untouched
    repo matches task.json, the reference solution passes, and a planted wrong change fails."""
    name = f"bench-dryrun-{task.name}{f'-{level}' if level else ''}-{stamp}"
    untouched = MINI.expected(task, "untouched", level)
    row: dict = {"task": task.name, "level": level, "mode": "dry-run", "image": opts.image}
    try:
        start_container(opts.image, name, with_auth=False, model=opts.model)
        init_repo(name, task)
        row["factory_setup"] = factory_setup(name, dry_run=True)
        base = must(dexec(name, "git rev-parse HEAD"), "base sha").stdout.strip()
        # The post-setup /work, graded as a factory trial is, with the untouched reply fixture.
        graded = grade(name, task, base, level=level, reply=MINI.reply_text(task, "untouched", level))
        row["post_setup_hidden"] = "pass" if graded["task_pass"] else "fail"
        row["post_setup_ok"] = (
            row["post_setup_hidden"] == untouched
            and graded["diff_added"] == graded["diff_removed"] == 0
            and graded["slop"].get("net_code_lines") == 0
            and row["factory_setup"]["doctor_healthy"] is True
        )
        post = row["post_setup_ok"]
        row.update(MINI.check_task(DockerBox(name), task, level))
        row["post_setup_ok"] = post
        row["ok"] = row["ok"] and post
    except (BenchError, subprocess.TimeoutExpired, OSError) as exc:
        row["error"], row["ok"] = str(exc), False
    finally:
        sh(["docker", "rm", "-f", name])
    return row


def parse_args(argv: list[str]) -> argparse.Namespace:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--image", default="localhost/factory-bench:dev")
    ap.add_argument("--tasks", nargs="*", help="task ids (default: all)")
    ap.add_argument("--arms", nargs="*", choices=ARMS, default=list(ARMS))
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--max-turns", type=int, default=200)
    ap.add_argument("--max-budget-usd", type=float, default=10.0)
    ap.add_argument("--timeout", type=int, default=2400, help="wall seconds per agent run")
    ap.add_argument("--model", default=DEFAULT_MODEL, help="session and forced subagent model for every arm")
    ap.add_argument("--jobs", type=int, default=1, help="trials run at once, one container each")
    ap.add_argument("--open-bash", action="store_true",
                    help="allow every Bash command for every arm (the container is disposable)")
    who = ap.add_mutually_exclusive_group()
    who.add_argument("--attended", action="store_true",
                     help="leave FACTORY_UNATTENDED unset, so the factory may ask the simulated user")
    who.add_argument("--unattended", action="store_true",
                     help="H40: no simulated user; vague asks end with the ASSUMPTIONS sentence (assumptions.py)")
    ap.add_argument("--dry-run", action="store_true", help="set up and check graders; never runs claude")
    ap.add_argument("--tasks-dir", type=Path, default=TASKS,
                    help="folder of task folders, e.g. bench/mini/vague or bench/mini/probes (default: bench/tasks)")
    ap.add_argument("--level", nargs="*",
                    help="ask levels to run, e.g. L0 L2 or ask_true ask_false (default: every level a task has)")
    ap.add_argument("--simuser-judge", choices=SIMJUDGE.MODES, default="keywords",
                    help="how the simulated user reads questions: keywords, or a model judge in a sidecar (simjudge.py)")
    ap.add_argument("--judge-model", default=SIMJUDGE.DEFAULT_MODEL, help="model for --simuser-judge model")
    ap.add_argument("--local", action="store_true",
                    help="with --dry-run: check graders on this machine, without Docker")
    return ap.parse_args(argv)


def main(argv: list[str]) -> int:
    opts = parse_args(argv)
    note = ""
    try:
        if opts.local and not opts.dry_run:
            raise BenchError("--local only checks graders; use it with --dry-run")
        tasks = load_tasks(opts.tasks, opts.tasks_dir)
        levels = {t: MINI.plan_levels(t, opts.level) for t in tasks}
        tasks = [t for t in tasks if levels[t]]  # with --level, a task with none of them is skipped
        if not tasks:
            raise BenchError(f"no task has any of the levels {opts.level}")
        if not opts.local:
            check_marketplace()
            must(sh(["docker", "image", "inspect", opts.image]), f"image {opts.image} (build it first)")
        if not opts.dry_run and not auth_vars(os.environ):
            load_dotenv_auth(ROOT / ".env", os.environ)
        if not opts.dry_run and not auth_vars(os.environ):
            raise BenchError(
                f"set one of {AUTH_ENV} in the shell that runs the bench, or in {ROOT / '.env'} "
                "(git-ignored); a `!` command in Claude Code uses the session's shell"
            )
        if not opts.local:
            note = arm_preflight(opts.arms)
            if note and not opts.dry_run:
                raise BenchError(note)
    except (BenchError, MINI.LayoutError) as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    RESULTS.mkdir(exist_ok=True)
    raw_dir = RESULTS / stamp
    if not opts.dry_run:
        raw_dir.mkdir()
    out = RESULTS / f"{stamp}{'-dryrun' if opts.dry_run else ''}.jsonl"
    rows = []
    with ExitStack() as stack, out.open("w") as fh:
        try:
            opts.judge = SIMJUDGE.start(stack, opts, stamp)  # one sidecar per run, removed on exit
        except BenchError as exc:
            print(f"error: {exc}", file=sys.stderr)
            return 2
        plan = [(t, lv, None, 0) for t in tasks for lv in levels[t]] if opts.dry_run else [
            (t, lv, arm, n) for t in tasks for lv in levels[t] for arm in opts.arms for n in range(1, opts.trials + 1)
        ]
        lock = threading.Lock()

        def one(item: tuple) -> None:
            task, level, arm, trial = item
            print(f"running {task.name} {level or ''} {arm or 'dry-run'} {trial or ''}".rstrip(), file=sys.stderr)
            if opts.dry_run:
                row = MINI.local_check_task(task, level) if opts.local else dry_run_task(task, opts, stamp, level)
            else:
                row = run_trial(task, arm, trial, opts, stamp, raw_dir, level)
            with lock:
                rows.append(row)
                fh.write(json.dumps(row) + "\n")
                fh.flush()

        with ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as pool:
            list(pool.map(one, plan))
    rows.sort(key=lambda r: (r["task"], r.get("level") or "", r.get("arm") or "", r.get("trial") or 0))
    summary = summarize(rows, opts.dry_run) + (f"\nNote: {note}; that arm cannot run until it stages.\n" if note else "")
    if note:
        print(f"note: {note}", file=sys.stderr)
    out.with_suffix(".md").write_text(summary)
    print(summary)
    print(f"wrote {out} and {out.with_suffix('.md')}", file=sys.stderr)
    if opts.dry_run:
        return 0 if all(r.get("ok") for r in rows) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
