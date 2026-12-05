"""Run the SWE-bench Pro V2 A/B locally: both arms per task, then a fresh-image regrade.

For each task id the script copies the task with the agent network opened (Docker Desktop's
kernel cannot lock it; see README.md), runs one Harbor job per arm on the same pulled image,
regrades the captured patches, then removes the image. Arms interleave per task, so API or
quota drift over a long run hits both arms alike.

Auth comes from the shell or the git-ignored repository `.env`; it is passed to Harbor through
the process environment only, never on the command line.
"""
from __future__ import annotations

import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
VENDOR = HERE / "vendor" / "SWE-bench_Pro-os" / "v2"
HARBOR = HERE / ".venv" / "bin" / "harbor"
ARMS = {"baseline": "arms:BaselineClaude", "factory": "arms:FactoryClaude", "pstack": "arms:PstackClaude"}
# Exceptions that will void every later trial too: stop the pass instead of burning through it.
FATAL = {"AgentAuthenticationError", "AuthenticationError", "ApiUsageLimitError",
         "PermissionDeniedError", "ModelNotFoundError"}
MAX_CONSECUTIVE_VOID = 3


def load_bench_run():
    spec = importlib.util.spec_from_file_location("bench_run", ROOT / "bench" / "run.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def read_ids(spec: str) -> list[str]:
    path = Path(spec)
    if "," not in spec and path.is_file():
        lines = path.read_text().splitlines()
    else:
        lines = spec.split(",")
    ids = [part.strip() for line in lines if not line.startswith("#") for part in line.split(",")]
    return [i for i in ids if i]


def open_network_copy(task_id: str, dest_root: Path) -> Path:
    """Copy one task and set only the agent phase's network to public."""
    src = VENDOR / "tasks" / task_id
    if not (src / "task.toml").is_file():
        raise SystemExit(f"unknown task {task_id}: no {src / 'task.toml'}")
    dest = dest_root / task_id
    if dest.exists():
        shutil.rmtree(dest)
    shutil.copytree(src, dest)
    toml = dest / "task.toml"
    text, count = re.subn(
        r'(\[agent\][^\[]*?network_mode = )"no-network"', r'\1"public"', toml.read_text(), count=1,
    )
    if count != 1:
        raise SystemExit(f"{toml}: no [agent] network_mode = \"no-network\" to open")
    toml.write_text(text)
    return dest


def job_outcome(job: Path, trials: int) -> tuple[str, set[str]]:
    """`scored` when every expected trial has a regrade reward, `missing` when the job never
    ran, else `void`; plus the exception types the job's trials recorded."""
    if not job.is_dir():
        return "missing", set()
    rewards, kinds = 0, set()
    for result in job.glob("*/result.json"):
        try:
            info = json.loads(result.read_text()).get("exception_info") or {}
        except (OSError, json.JSONDecodeError):
            info = {}
        if info.get("exception_type"):
            kinds.add(info["exception_type"])
        try:
            graded = json.loads((result.parent / "regrade" / "regrade.json").read_text())
        except (OSError, json.JSONDecodeError):
            continue
        rewards += graded.get("reward") is not None
    return ("scored" if rewards >= trials else "void"), kinds


def set_aside(job: Path, run: str) -> Path:
    """Move a void job out of the run, so a rerun starts clean and nothing scored is lost."""
    void_root = job.parent.parent / f"{run}-void"
    void_root.mkdir(exist_ok=True)
    n = sum(1 for p in void_root.iterdir() if p.name.startswith(job.name))
    dest = void_root / f"{job.name}.{n}"
    job.rename(dest)
    return dest


def image_of(task: Path) -> str:
    for line in (task / "task.toml").read_text().splitlines():
        if line.startswith("docker_image"):
            return line.split("=", 1)[1].strip().strip('"')
    raise SystemExit(f"no docker_image in {task / 'task.toml'}")


def harbor_cmd(task: Path, arm: str, opts: argparse.Namespace, jobs: Path) -> list[str]:
    cmd = [
        str(HARBOR), "run", "-p", str(task), "-a", ARMS[arm], "-m", opts.model,
        "-e", "docker", "-n", "1", "-k", str(opts.trials), "-o", str(jobs),
        "--job-name", f"{arm}__{task.name}",
        "--ak", "disable_web_search=true", "--ae", "FACTORY_UNATTENDED=1",
        # Harbor's default exclusions keep agent outcomes (timeouts, non-zero exits) out of
        # retries, so this reruns infrastructure failures only, replacing the failed trial.
        "--max-retries", "2",
    ]
    if opts.claude_version:
        cmd += ["--ak", f"version={opts.claude_version}"]
    return cmd


def rotate(arms: list[str], index: int) -> list[str]:
    """Arm order for the index-th task: rotated, so no arm always runs first or last."""
    shift = index % len(arms) if arms else 0
    return arms[shift:] + arms[:shift]


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--ids", required=True, help="file of task ids, or comma-separated ids")
    ap.add_argument("--run", required=True, help="run name; output goes to jobs/<run>/")
    ap.add_argument("--arms", default="baseline,factory")
    ap.add_argument("--trials", type=int, default=1)
    ap.add_argument("--model", default="anthropic/claude-sonnet-5-5")
    ap.add_argument("--claude-version", default=None, help="pin the Claude Code version")
    ap.add_argument("--keep-images", action="store_true")
    ap.add_argument("--dry-run", action="store_true", help="print the plan; run nothing")
    opts = ap.parse_args(argv)

    arms = [a for a in opts.arms.split(",") if a]
    unknown = set(arms) - set(ARMS)
    if unknown:
        raise SystemExit(f"unknown arms {sorted(unknown)}; choose from {sorted(ARMS)}")
    env = dict(os.environ)
    bench = load_bench_run()
    if not bench.auth_vars(env):
        bench.load_dotenv_auth(ROOT / ".env", env)
    if not opts.dry_run and not bench.auth_vars(env):
        raise SystemExit(f"set one of {bench.AUTH_ENV} in the shell or in {ROOT / '.env'}")
    env["DOCKER_DEFAULT_PLATFORM"] = "linux/amd64"
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(HERE), env.get("PYTHONPATH")]))

    jobs = HERE / "jobs" / opts.run
    tasks_root = jobs / "tasks"
    tasks_root.mkdir(parents=True, exist_ok=True)
    void_streak = 0
    for index, task_id in enumerate(read_ids(opts.ids)):
        task = open_network_copy(task_id, tasks_root)
        for arm in rotate(arms, index):
            job = jobs / f"{arm}__{task_id}"
            state, _ = job_outcome(job, opts.trials)
            if state == "scored":
                print(f"skip {job.name}: already scored", flush=True)
                continue
            cmd = harbor_cmd(task, arm, opts, jobs)
            print(" ".join(cmd), flush=True)
            if opts.dry_run:
                continue
            if state == "void":
                print(f"set aside void job: {set_aside(job, opts.run)}", flush=True)
            subprocess.run(cmd, env=env, cwd=HERE, check=False)
            subprocess.run([sys.executable, str(HERE / "regrade.py"), str(job)], env=env, check=False)
            state, kinds = job_outcome(job, opts.trials)
            void_streak = 0 if state == "scored" else void_streak + 1
            if kinds & FATAL or void_streak >= MAX_CONSECUTIVE_VOID:
                print(f"stopping: {sorted(kinds & FATAL) or f'{void_streak} void jobs in a row'}; "
                      "fix the cause and rerun the same command to resume", flush=True)
                return 2
        if not opts.dry_run and not opts.keep_images:
            subprocess.run(["docker", "rmi", image_of(task)], capture_output=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
