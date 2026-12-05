#!/usr/bin/env python3
"""Small A/B benchmark: Claude Code alone versus Claude Code with Software Factory.

Each trial runs in a fresh Docker container. Standard library only. See README.md.
"""
from __future__ import annotations

import argparse
import importlib.util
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
from datetime import datetime, timezone
from pathlib import Path

BENCH = Path(__file__).resolve().parent
ROOT = BENCH.parent
TASKS = BENCH / "tasks"
RESULTS = BENCH / "results"
AUTH_ENV = ("ANTHROPIC_API_KEY", "CLAUDE_CODE_OAUTH_TOKEN")
MARKETPLACE = "software-factory"
MODULES = ("factory", "factory-design")
ARMS = ("baseline", "factory", "pstack")
FACTORY_SRC = "/opt/factory-src"
# Every arm runs this model, and every subagent is forced onto it, so no arm escalates to a
# larger model (pstack's own agent file names Opus). code.claude.com/docs/en/sub-agents
DEFAULT_MODEL = "claude-sonnet-5-5"
LARGER_MODELS = ("opus", "fable")


def load_pstack():
    """bench/swe-pro/pstack.py holds pstack's pin and staging; it does not need Harbor."""
    spec = importlib.util.spec_from_file_location("bench_pstack", BENCH / "swe-pro" / "pstack.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


PSTACK = load_pstack()
# Both arms get exactly these tools pre-approved. The factory arm also gets the allow rules
# its own setup merges into .claude/settings.json; that difference is part of what we measure.
SHARED_TOOLS = (
    "Read", "Glob", "Grep", "Edit", "Write", "Skill", "Agent",
    "Bash(python3 -m pytest *)", "Bash(python3 -m pytest)", "Bash(python3 *)",
    "Bash(git status *)", "Bash(git status)", "Bash(git diff *)", "Bash(git diff)",
    "Bash(git log *)", "Bash(git add *)", "Bash(git commit *)",
)
TRUST_SCRIPT = """python3 - <<'PY'
import json, pathlib
p = pathlib.Path.home() / ".claude.json"
d = json.loads(p.read_text()) if p.exists() else {}
d.setdefault("projects", {}).setdefault("/work", {})["hasTrustDialogAccepted"] = True
p.write_text(json.dumps(d))
PY"""
LOCAL_MARKETPLACE_SCRIPT = """python3 - <<'PY'
import json, pathlib
p = pathlib.Path("/work/.claude/settings.json")
d = json.loads(p.read_text())
d.setdefault("extraKnownMarketplaces", {})["%s"] = {"source": {"source": "directory", "path": "%s"}}
p.write_text(json.dumps(d, indent=2) + "\\n")
PY""" % (MARKETPLACE, FACTORY_SRC)


class BenchError(RuntimeError):
    pass


def sh(args: list[str], timeout: float = 300) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout, check=False)


def dexec(name: str, script: str, user: str = "bench", timeout: float = 300) -> subprocess.CompletedProcess:
    return sh(["docker", "exec", "-u", user, "-w", "/work", name, "bash", "-c", script], timeout=timeout)


def must(proc: subprocess.CompletedProcess, what: str) -> subprocess.CompletedProcess:
    if proc.returncode != 0:
        raise BenchError(f"{what} failed (exit {proc.returncode}): {(proc.stderr or proc.stdout).strip()[-600:]}")
    return proc


def copy_in(name: str, src: Path, dest: str, owner: str = "bench") -> None:
    must(dexec(name, f"mkdir -p {dest}", user="root"), f"mkdir {dest}")
    must(sh(["docker", "cp", f"{src}/.", f"{name}:{dest}"]), f"copy {src.name} to {dest}")
    fix = f"chown -R bench:bench {dest}" if owner == "bench" else f"chmod -R a+rX {dest}"
    must(dexec(name, fix, user="root"), f"permissions on {dest}")


def load_tasks(names: list[str] | None) -> list[Path]:
    found = sorted(p.parent for p in TASKS.glob("*/task.json"))
    if names:
        found = [p for p in found if p.name in names]
        missing = set(names) - {p.name for p in found}
        if missing:
            raise BenchError(f"unknown tasks: {sorted(missing)}")
    return found


def check_marketplace() -> None:
    listed = {p["name"] for p in json.loads((ROOT / ".claude-plugin" / "marketplace.json").read_text())["plugins"]}
    missing = [m for m in MODULES if m not in listed]
    if missing:
        raise BenchError(f"marketplace.json does not list {missing}; the factory arm needs them")


def load_dotenv_auth(path: Path, env) -> list[str]:
    """Fill missing auth variables from a git-ignored `.env` (KEY=VALUE lines, optional
    `export`, optional quotes). Only AUTH_ENV names are read; values are never printed."""
    if not path.is_file():
        return []
    loaded = []
    for line in path.read_text().splitlines():
        key, sep, value = line.strip().removeprefix("export ").partition("=")
        key, value = key.strip(), value.strip().strip("'\"")
        if sep and key in AUTH_ENV and value and not env.get(key):
            env[key] = value
            loaded.append(key)
    return loaded


def auth_vars(env) -> list[str]:
    """The one auth variable to pass in. Under `claude -p` ANTHROPIC_API_KEY beats
    CLAUDE_CODE_OAUTH_TOKEN, so passing both would bill the API key silently; the OAuth
    token wins here when both are set (code.claude.com/docs/en/authentication)."""
    if env.get("CLAUDE_CODE_OAUTH_TOKEN"):
        return ["CLAUDE_CODE_OAUTH_TOKEN"]
    return ["ANTHROPIC_API_KEY"] if env.get("ANTHROPIC_API_KEY") else []


def start_container(image: str, name: str, with_auth: bool, model: str = DEFAULT_MODEL) -> list[str]:
    """Start a container. Auth goes in by variable name only, so values never enter argv or logs.

    FACTORY_UNATTENDED=1 is set for both arms: the factory parks on a question instead of
    waiting, and the baseline never reads it."""
    args, used = ["docker", "run", "-d", "--name", name, "--env", "FACTORY_UNATTENDED=1",
                  "--env", f"CLAUDE_CODE_SUBAGENT_MODEL={model}", "--env", "CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1"], []
    for var in auth_vars(os.environ) if with_auth else ():
        args += ["--env", var]
        used.append(var)
    must(sh(args + [image, "sleep", "infinity"]), "docker run")
    return used


def init_repo(name: str, task: Path) -> None:
    copy_in(name, task / "repo", "/work")
    must(dexec(name, "git init -q && git add -A && git commit -qm base"), "git init")


def claude_cli(name: str, args: str, dry_run: bool, timeout: float = 300) -> subprocess.CompletedProcess:
    """The only place the harness itself calls the claude binary. Never reached in a dry run."""
    if dry_run:
        raise BenchError("claude must not run in a dry run")
    return dexec(name, f"claude {args}", timeout=timeout)


def factory_setup(name: str, dry_run: bool) -> dict:
    """Install the plugins from this checkout and run the kernel's setup. Not measured."""
    must(dexec(name, f"mkdir -p {FACTORY_SRC}", user="root"), "mkdir factory src")
    for part in (".claude-plugin", "plugins"):
        must(sh(["docker", "cp", str(ROOT / part), f"{name}:{FACTORY_SRC}/{part}"]), f"copy {part}")
    must(dexec(name, f"chmod -R a+rX {FACTORY_SRC}", user="root"), "chmod factory src")
    kernel = f"python3 {FACTORY_SRC}/plugins/factory/bin/factory --project /work"
    must(dexec(name, f"{kernel} setup"), "factory setup")
    must(dexec(name, f"{kernel} config set-checks --test 'python3 -m pytest -q'"), "factory set-checks")
    must(dexec(name, f"{kernel} setup"), "factory setup after set-checks")  # allows the test command
    # setup declares the marketplace with a GitHub source; point it at the local copy so the
    # session does not re-fetch the published plugins over the code under test.
    must(dexec(name, LOCAL_MARKETPLACE_SCRIPT), "local marketplace source")
    doctor = parse_result(dexec(name, f"{kernel} doctor").stdout)
    info: dict = {"doctor_healthy": doctor.get("healthy"), "doctor_faults": doctor.get("faults"), "plugins": "skipped (dry run)"}
    if not dry_run:
        must(claude_cli(name, f"plugin marketplace add {FACTORY_SRC}", dry_run), "marketplace add")
        for module in MODULES:
            must(claude_cli(name, f"plugin install {module}@{MARKETPLACE} --scope project", dry_run), f"install {module}")
        listed = claude_cli(name, "plugin list --json", dry_run)
        info["plugins"] = listed.stdout.strip()[-4000:]
        info["plugins_ok"] = all(f"{m}@{MARKETPLACE}" in listed.stdout for m in MODULES)
    must(dexec(name, "git add -A && git commit -qm 'factory setup'"), "commit setup")
    return info


def pstack_setup(name: str) -> dict:
    """Install pstack at its pinned commit, project scope, with every role on the session model."""
    staged = PSTACK.stage_pstack()
    try:
        must(dexec(name, f"mkdir -p {PSTACK.PSTACK_SRC}", user="root"), "mkdir pstack src")
        for part in (".claude-plugin", "pstack"):
            must(sh(["docker", "cp", str(staged / part), f"{name}:{PSTACK.PSTACK_SRC}/{part}"]), f"copy {part}")
    finally:
        subprocess.run(["rm", "-rf", str(staged)], check=False)
    must(dexec(name, f"chmod -R a+rX {PSTACK.PSTACK_SRC}", user="root"), "chmod pstack src")
    rule = shlex.quote(PSTACK.PSTACK_RULE)
    must(dexec(name, f'mkdir -p "$HOME/.claude/rules" && printf %s {rule} > "$HOME/.claude/rules/pstack-models.md"'), "pstack rule")
    must(claude_cli(name, f"plugin marketplace add {PSTACK.PSTACK_SRC}", False), "pstack marketplace add")
    must(claude_cli(name, f"plugin install pstack@{PSTACK.PSTACK_MARKETPLACE} --scope project", False), "install pstack")
    listed = claude_cli(name, "plugin list --json", False)
    must(dexec(name, "git add -A && git commit -qm 'pstack setup' || true"), "commit setup")
    return {"pstack_commit": PSTACK.PSTACK_COMMIT, "plugins": listed.stdout.strip()[-4000:],
            "plugins_ok": f"pstack@{PSTACK.PSTACK_MARKETPLACE}" in listed.stdout}


def parse_result(stdout: str) -> dict:
    for chunk in (stdout.strip(), *reversed(stdout.strip().splitlines())):
        try:
            data = json.loads(chunk)
        except ValueError:
            continue
        if isinstance(data, dict):
            return data
    return {}


def denied_calls(data: dict) -> list[str]:
    """Each denied call as `Tool: input`, cut to 200 characters, so a denial can be diagnosed."""
    out = []
    for d in data.get("permission_denials") or []:
        inp = d.get("tool_input") or {}
        detail = inp.get("command") or inp.get("file_path") or json.dumps(inp, sort_keys=True)
        out.append(f"{d.get('tool_name')}: {detail}"[:200])
    return out


def step_prompts(task: Path) -> list[Path]:
    """The first prompt, then a saga's follow-up requests steps/step2.md, step3.md, ... in order."""
    later = sorted(task.glob("steps/step*.md"), key=lambda p: int(re.sub(r"\D", "", p.stem) or 0))
    return [task / "prompt.md", *later]


def hidden_dirs(task: Path, upto: int | None) -> list[str]:
    """A saga grades step k with hidden/step1..step k, so every earlier step is a regression test."""
    if not (task / "hidden" / "step1").is_dir():
        return ["/grader"]
    count = upto or len(step_prompts(task))
    return [f"/grader/step{k}" for k in range(1, count + 1)]


def run_agent(name: str, arm: str, task: Path, opts: argparse.Namespace, raw_dir: Path, trial_id: str,
              prompt_path: Path | None = None) -> dict:
    prompt = (prompt_path or task / "prompt.md").read_text().strip()
    if arm == "factory":
        prompt = f"/factory:start {prompt}"
    elif arm == "pstack":
        prompt = f"{PSTACK.PSTACK_ENTRY} {prompt}"
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "prompt.md").write_text(prompt + "\n")
        copy_in(name, Path(tmp), "/bench")
    flags = [
        "--output-format", "json", "--max-turns", str(opts.max_turns),
        "--permission-mode", "dontAsk", "--max-budget-usd", str(opts.max_budget_usd),
    ]
    flags += ["--model", opts.model, "--allowedTools", *SHARED_TOOLS, *(["Bash"] if opts.open_bash else [])]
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
    }


def pytest_counts(output: str) -> dict:
    """Passed, failed and errored counts from pytest's last summary line."""
    lines = [l for l in output.strip().splitlines() if re.search(r"\d+ (passed|failed|errors?)\b", l)]
    last = lines[-1] if lines else ""
    found = {kind: int(n) for n, kind in re.findall(r"(\d+) (passed|failed|error)", last)}
    return {kind: found.get(kind, 0) for kind in ("passed", "failed", "error")}


def grade(name: str, task: Path, base: str, upto: int | None = None) -> dict:
    """Copy the hidden tests in only now, run them against the working tree, then remove them so
    a later saga step never sees them."""
    copy_in(name, task / "hidden", "/grader")
    copy_in(name, task / "repo", "/orig")
    with tempfile.TemporaryDirectory() as tmp:
        (Path(tmp) / "slop.py").write_text((BENCH / "slop.py").read_text())
        copy_in(name, Path(tmp), "/bench")
    pytest = "python3 -m pytest -q -p no:cacheprovider"
    # Only python3 on PATH: an implementation that shells out to git or node (the oracles some
    # hidden tests were generated from) fails instead of passing.
    must(dexec(name, 'mkdir -p /tmp/gradebin && ln -sf "$(command -v python3)" /tmp/gradebin/python3'), "grade bin")
    dirs = " ".join(hidden_dirs(task, upto))
    hidden = dexec(name, f"cd /work && PATH=/tmp/gradebin PYTHONPATH=/work {pytest} --import-mode=importlib {dirs}", timeout=600)
    visible = dexec(name, f"{pytest} tests", timeout=300)
    slop = dexec(name, "python3 /bench/slop.py /orig /work")
    if upto is not None:
        must(dexec(name, "rm -rf /grader /orig", user="root"), "remove hidden tests")
    dexec(name, "git add -N .")  # count new untracked files in the diff too
    numstat = dexec(name, f"git diff --numstat {base} -- . ':(exclude).factory' ':(exclude).claude'")
    added = removed = 0
    for line in numstat.stdout.splitlines():
        a, r, _ = (line.split("\t") + ["", "", ""])[:3]
        added += int(a) if a.isdigit() else 0
        removed += int(r) if r.isdigit() else 0
    counts = pytest_counts(hidden.stdout)
    return {
        "hidden_pass": hidden.returncode == 0,
        "hidden_passed": counts["passed"],
        "hidden_total": counts["passed"] + counts["failed"] + counts["error"],
        "hidden_tail": hidden.stdout.strip()[-400:],
        "visible_pass": visible.returncode == 0,
        "slop": parse_result(slop.stdout),
        "diff_added": added,
        "diff_removed": removed,
        "branch": dexec(name, "git branch --show-current").stdout.strip(),
        "worktrees": dexec(name, "git worktree list").stdout.strip(),
    }


def run_trial(task: Path, arm: str, trial: int, opts: argparse.Namespace, stamp: str, raw_dir: Path) -> dict:
    trial_id = f"{arm}-{task.name}-{trial}-{stamp}"
    name = f"bench-{trial_id}"
    row: dict = {"task": task.name, "arm": arm, "trial": trial, "image": opts.image, "model": opts.model}
    try:
        row["auth_env"] = start_container(opts.image, name, with_auth=True)
        if not row["auth_env"]:
            raise BenchError(f"set one of {AUTH_ENV} on the host")
        init_repo(name, task)
        must(dexec(name, TRUST_SCRIPT), "trust /work")
        if arm == "factory":
            row["setup"] = factory_setup(name, dry_run=False)
            row["valid"] = row["setup"].get("plugins_ok", False)
        elif arm == "pstack":
            row["setup"] = pstack_setup(name)
            row["valid"] = row["setup"].get("plugins_ok", False)
        else:
            row["valid"] = True
        base = must(dexec(name, "git rev-parse HEAD"), "base sha").stdout.strip()
        prompts = step_prompts(task)
        if len(prompts) > 1:
            row.update(run_saga(name, arm, task, opts, raw_dir, trial_id, base, prompts))
            return row
        row.update(run_agent(name, arm, task, opts, raw_dir, trial_id))
        # A run that hit the turn, budget or wall cap shipped whatever it had: it is graded and
        # counts, so a heavier arm's caps show up as failures instead of vanishing. A crash with
        # no result object is a harness fault and does not count.
        row["capped"] = row["exit_code"] == 124 or str(row["subtype"] or "").startswith("error_max")
        clean = row["exit_code"] == 0 and row["subtype"] is not None and row["is_error"] is not True
        row["valid"] = row["valid"] and (clean or row["capped"])
        row["valid"] = row["valid"] and not row["escalated"]
        row.update(grade(name, task, base))
        diff = dexec(name, f"git diff {base} -- . ':(exclude).factory' ':(exclude).claude'")
        (raw_dir / f"{trial_id}.diff").write_text(diff.stdout)
    except (BenchError, subprocess.TimeoutExpired, OSError) as exc:
        row["error"] = str(exc)
    finally:
        sh(["docker", "rm", "-f", name])
    return row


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


def dry_run_task(task: Path, opts: argparse.Namespace, stamp: str) -> dict:
    """Set up the repo and the factory arm without claude, then check the graders: the untouched
    repo matches task.json, the reference solution passes, and a planted wrong change fails."""
    name = f"bench-dryrun-{task.name}-{stamp}"
    spec = json.loads((task / "task.json").read_text())
    row: dict = {"task": task.name, "mode": "dry-run", "image": opts.image}
    try:
        start_container(opts.image, name, with_auth=False)
        init_repo(name, task)
        row["factory_setup"] = factory_setup(name, dry_run=True)
        base = must(dexec(name, "git rev-parse HEAD"), "base sha").stdout.strip()
        graded = grade(name, task, base)  # the post-setup /work, as a factory trial is graded
        row["post_setup_hidden"] = "pass" if graded["hidden_pass"] else "fail"
        row["post_setup_ok"] = (
            row["post_setup_hidden"] == spec["untouched"]
            and graded["diff_added"] == graded["diff_removed"] == 0
            and graded["slop"].get("net_code_lines") == 0
            and row["factory_setup"]["doctor_healthy"] is True
        )
        checks = {"untouched": spec["untouched"], "solution": "pass", "wrong": "fail"}
        pytest = "python3 -m pytest -q -p no:cacheprovider"
        for variant, expect in checks.items():
            if variant != "untouched" and not (task / variant).is_dir():
                continue
            copy_in(name, task / "repo", f"/check/{variant}")
            source = task / variant
            if variant == "solution" and (source / "step1").is_dir():
                source = source / f"step{len(step_prompts(task))}"  # a saga's final snapshot
            if variant != "untouched":
                copy_in(name, source, f"/check/{variant}")
            dirs = " ".join(hidden_dirs(task, None))
            proc = dexec(name, f"cd /check/{variant} && PATH=/tmp/gradebin PYTHONPATH=. {pytest} --import-mode=importlib {dirs}")
            got = "pass" if proc.returncode == 0 else "fail"
            row[f"{variant}_hidden"] = got
            row[f"{variant}_ok"] = got == expect
        visible = dexec(name, f"cd /check/untouched && {pytest} tests")
        row["visible_pass_untouched"] = visible.returncode == 0
        row["ok"] = row["visible_pass_untouched"] and all(v for k, v in row.items() if k.endswith("_ok"))
    except (BenchError, subprocess.TimeoutExpired, OSError) as exc:
        row["error"], row["ok"] = str(exc), False
    finally:
        sh(["docker", "rm", "-f", name])
    return row


def summarize(rows: list[dict], dry_run: bool) -> str:
    if dry_run:
        lines = ["| task | untouched | solution | wrong | visible | post-setup | ok |", "|---|---|---|---|---|---|---|"]
        for r in rows:
            lines.append(
                f"| {r['task']} | {r.get('untouched_hidden', '-')} | {r.get('solution_hidden', '-')} | "
                f"{r.get('wrong_hidden', '-')} | {r.get('visible_pass_untouched', '-')} | "
                f"{r.get('post_setup_ok', '-')} | {r.get('ok')} |"
                + (f" error: {r['error']}" if r.get("error") else "")
            )
        return "\n".join(lines) + "\n"
    head = "| task | arm | trial | valid | hidden pass | hidden tests | visible pass | cost USD | turns | out tokens | seconds | denials* | asked | net lines | dup bodies | unused imports |"
    lines = [head, "|" + "---|" * (head.count("|") - 1)]
    for r in rows:
        s = r.get("slop") or {}
        lines.append(
            f"| {r['task']} | {r['arm']} | {r['trial']} | {r.get('valid')}{' capped' if r.get('capped') else ''} | {r.get('hidden_pass')}"
            f"{f' ({r["steps_passed"]}/{len(r["steps"])} steps)' if r.get('steps') else ''} | "
            f"{r.get('hidden_passed')}/{r.get('hidden_total')} | {r.get('visible_pass')} | {r.get('cost_usd')} | {r.get('num_turns')} | {r.get('output_tokens')} | "
            f"{r.get('wall_seconds')} | {r.get('permission_denials')} | {r.get('asked_question')} | "
            f"{s.get('net_code_lines')} | {s.get('duplicate_bodies_after')} | {s.get('unused_imports_after')} |"
            + (f" error: {r['error']}" if r.get("error") else "")
        )
    lines += ["", "Totals per arm (valid trials only):", ""]
    for arm in ARMS:
        mine = [r for r in rows if r["arm"] == arm and r.get("valid") and "error" not in r]
        cost = sum(r.get("cost_usd") or 0 for r in mine)
        passed = sum(1 for r in mine if r.get("hidden_pass"))
        tests = sum(r.get("hidden_passed") or 0 for r in mine)
        total = sum(r.get("hidden_total") or 0 for r in mine)
        lines.append(f"- {arm}: {passed}/{len(mine)} hidden passes, {tests}/{total} hidden tests, "
                     f"total cost {cost:.2f} USD")
    lines.append("\n*denials: length of permission_denials in the result; whether hook denials count is not documented.")
    denied = [(r, d) for r in rows for d in r.get("denied") or []]
    if denied:
        lines += ["", "Denied calls:", ""]
        lines += [f"- {r['arm']} {r['task']} {r['trial']}: `{d}`" for r, d in denied]
    return "\n".join(lines) + "\n"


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
    ap.add_argument("--dry-run", action="store_true", help="set up and check graders; never runs claude")
    return ap.parse_args(argv)


def main(argv: list[str]) -> int:
    opts = parse_args(argv)
    try:
        tasks = load_tasks(opts.tasks)
        check_marketplace()
        must(sh(["docker", "image", "inspect", opts.image]), f"image {opts.image} (build it first)")
        if not opts.dry_run and not auth_vars(os.environ):
            load_dotenv_auth(ROOT / ".env", os.environ)
        if not opts.dry_run and not auth_vars(os.environ):
            raise BenchError(
                f"set one of {AUTH_ENV} in the shell that runs the bench, or in {ROOT / '.env'} "
                "(git-ignored); a `!` command in Claude Code uses the session's shell"
            )
    except BenchError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 2
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    RESULTS.mkdir(exist_ok=True)
    raw_dir = RESULTS / stamp
    if not opts.dry_run:
        raw_dir.mkdir()
    out = RESULTS / f"{stamp}{'-dryrun' if opts.dry_run else ''}.jsonl"
    rows = []
    with out.open("w") as fh:
        plan = [(t, None, 0) for t in tasks] if opts.dry_run else [
            (t, arm, n) for t in tasks for arm in opts.arms for n in range(1, opts.trials + 1)
        ]
        lock = threading.Lock()

        def one(item: tuple) -> None:
            task, arm, trial = item
            print(f"running {task.name} {arm or 'dry-run'} {trial or ''}".rstrip(), file=sys.stderr)
            row = dry_run_task(task, opts, stamp) if opts.dry_run else run_trial(task, arm, trial, opts, stamp, raw_dir)
            with lock:
                rows.append(row)
                fh.write(json.dumps(row) + "\n")
                fh.flush()

        with ThreadPoolExecutor(max_workers=max(1, opts.jobs)) as pool:
            list(pool.map(one, plan))
    rows.sort(key=lambda r: (r["task"], r.get("arm") or "", r.get("trial") or 0))
    summary = summarize(rows, opts.dry_run)
    out.with_suffix(".md").write_text(summary)
    print(summary)
    print(f"wrote {out} and {out.with_suffix('.md')}", file=sys.stderr)
    if opts.dry_run:
        return 0 if all(r.get("ok") for r in rows) else 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
