"""Re-grade every trial's captured patch on a fresh copy of the task image.

The agent's sandbox is discarded; only `agent/model.patch` is applied to a pristine image and
the task's own `tests/test.sh` runs there, as Harbor's verifier does (`/tests` mounted, reward
in `/logs/verifier/reward.txt`). Scale's `patch_replay.py` maps patches by task name, so with
several trials per task it grades the first trial's patch every time; this script maps them
one trial directory at a time instead.
"""
from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

APPLY = (
    "cd /app 2>/dev/null || cd /testbed; "
    "if [ -s /replay/model.patch ]; then "
    "git apply --binary /replay/model.patch || git apply --3way /replay/model.patch "
    "|| { echo APPLY_FAILED; exit 0; }; fi; "
    "bash /tests/test.sh > /logs/verifier/test-stdout.txt 2>&1; echo DONE"
)


def trial_dirs(job: Path) -> list[Path]:
    return sorted(p.parent for p in job.glob("*/config.json") if (p.parent / "agent").is_dir())


def task_dir(trial: Path) -> Path:
    return Path(json.loads((trial / "config.json").read_text())["task"]["path"])


def image_of(task: Path) -> str:
    for line in (task / "task.toml").read_text().splitlines():
        if line.startswith("docker_image"):
            return line.split("=", 1)[1].strip().strip('"')
    raise ValueError(f"no docker_image in {task / 'task.toml'}")


def agent_ran(trial: Path) -> bool:
    """False when Harbor's own error policy says the trial has no valid reward (setup or
    install failed before the agent's work could count). Timeouts and non-zero exits are
    outcomes and are graded."""
    try:
        info = json.loads((trial / "result.json").read_text()).get("exception_info")
    except (OSError, json.JSONDecodeError):
        return True
    return not info or bool((info.get("policy") or {}).get("has_valid_reward", True))


def regrade(trial: Path, timeout: int) -> dict:
    task = task_dir(trial)
    patch = trial / "agent" / "model.patch"
    out = trial / "regrade"
    out.mkdir(exist_ok=True)
    if not agent_ran(trial):
        result = {"trial": trial.name, "patch_bytes": None, "apply_failed": False,
                  "timeout": False, "reward": None, "skipped": "infrastructure failure"}
        (out / "regrade.json").write_text(json.dumps(result, indent=1))
        return result
    with tempfile.TemporaryDirectory() as tmp:
        replay = Path(tmp)
        (replay / "model.patch").write_bytes(patch.read_bytes() if patch.exists() else b"")
        name = f"swepro-regrade-{trial.name}"[:120]
        cmd = [
            "docker", "run", "--rm", "--name", name, "--platform", "linux/amd64",
            "--cpus", "1", "--memory", "4g",
            "-v", f"{task / 'tests'}:/tests:ro", "-v", f"{replay}:/replay:ro",
            "-v", f"{out.resolve()}:/logs/verifier", image_of(task), "bash", "-c", APPLY,
        ]
        try:
            proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
            log = proc.stdout[-4000:] + proc.stderr[-4000:]
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True)
            log = "TIMEOUT"
    reward_file = out / "reward.txt"
    result = {
        "trial": trial.name,
        "patch_bytes": patch.stat().st_size if patch.exists() else None,
        "apply_failed": "APPLY_FAILED" in log,
        "timeout": log == "TIMEOUT",
        "reward": float(reward_file.read_text().strip()) if reward_file.exists() else None,
    }
    (out / "regrade.json").write_text(json.dumps({**result, "log_tail": log}, indent=1))
    return result


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("jobs", nargs="+", type=Path, help="Harbor job directories")
    ap.add_argument("--timeout", type=int, default=3300)
    ap.add_argument("--redo", action="store_true", help="re-grade trials already graded")
    opts = ap.parse_args(argv)
    for job in opts.jobs:
        for trial in trial_dirs(job):
            if not opts.redo and (trial / "regrade" / "regrade.json").exists():
                continue
            print(json.dumps(regrade(trial, opts.timeout)), flush=True)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
