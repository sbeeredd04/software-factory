"""Phase 1 exit run: 15 SWE-Pro tasks, baseline against the lean factory.

One trial per arm. Does not start a trial unless you omit --dry-run. The dry run
prints the plan, the Harbor commands, and a running cost of $0. A real run prints
the cost after every trial and stops before the next one once the cap is reached.

Network is locked when the host kernel has CONFIG_NFT_FIB_INET. Otherwise both arms
keep the same open network and the existing command audit is the record. That run is
not the Phase 1 exit. Native amd64 is the exit host; another architecture is named
and is not forced into emulation.
"""

from __future__ import annotations

import argparse
import gzip
import os
import re
import subprocess
import sys
from pathlib import Path

import run_swe_pro
import summarize
from harness import BASH_DEFAULT_TIMEOUT_MS

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
CATALOG = HERE / "results" / "hard51" / "ids.txt"
DEFAULT_IDS = HERE / "results" / "phase1" / "ids.txt"
COST_CAP = 30.0
# The design's short ids, in the design's order. Resolved against the HARD-51 catalog.
SHORT_IDS = (
    "ansible-de5858",
    "flipt-3d5a34",
    "flipt-cd18e5",
    "webclients-5f0745",
    "webclients-c5a208",
    "ansible-d33bed",
    "element-web-66d0b3",
    "vuls-e1fab8",
    "webclients-e65cc5",
    "ansible-40ade1",
    "element-web-772df3",
    "flipt-524f27",
    "vuls-ca3f6b",
    "teleport-1316e6",
    "openlibrary-0dc5b2",
)


def read_catalog(path: Path) -> list[str]:
    return [
        line.strip() for line in path.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.startswith("#")
    ]


def resolve_ids(shorts: list[str], catalog: list[str]) -> list[str]:
    """Map a short id onto the one HARD-51 instance id that contains it."""
    resolved = []
    for short in shorts:
        if short in catalog:
            resolved.append(short)
            continue
        matches = [full for full in catalog if short in full]
        if len(matches) != 1:
            shown = ", ".join(matches) or "nothing"
            raise SystemExit(f"{short} must match one HARD-51 id, found {shown}")
        resolved.append(matches[0])
    return resolved


def read_kernel_config() -> str | None:
    """Host kernel config, or None when this kernel does not expose it."""
    paths = [Path("/proc/config.gz"), Path(f"/boot/config-{os.uname().release}"), Path("/proc/config")]
    for path in paths:
        if not path.is_file():
            continue
        try:
            if path.suffix == ".gz":
                with gzip.open(path, "rt", encoding="utf-8", errors="replace") as handle:
                    return handle.read()
            return path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
    return None


def nft_fib_inet(text: str | None) -> bool:
    """True when the kernel can run Harbor's nft egress lock."""
    if not text:
        return False
    return re.search(r"(?m)^CONFIG_NFT_FIB_INET=[ym]$", text) is not None


def docker_platform(machine: str) -> tuple[str, bool]:
    """(docker platform, native amd64). Never reports an emulated platform as native."""
    if machine in ("x86_64", "amd64"):
        return "linux/amd64", True
    if machine in ("aarch64", "arm64"):
        return "linux/arm64", False
    return f"linux/{machine}", False


def pin(key: str) -> str:
    text = (ROOT / "docs" / "factory-v2" / "VERSIONS.md").read_text(encoding="utf-8")
    match = re.search(rf"(?m)^{re.escape(key)}=(\S+)", text)
    if match is None:
        raise SystemExit(f"docs/factory-v2/VERSIONS.md has no {key} pin")
    return match.group(1)


def harbor_model(model_pin: str) -> str:
    """Harbor's model flag. The pin is the model id; Harbor wants a provider prefix."""
    if "/" in model_pin:
        return model_pin
    return f"anthropic/{model_pin}"


def harbor_command(task: str, arm: str, model: str, claude_version: str, jobs: Path) -> list[str]:
    return [
        str(HERE / ".venv" / "bin" / "harbor"), "run",
        "-p", str(jobs / "tasks" / task),
        "-a", run_swe_pro.ARMS[arm],
        "-m", model,
        "-e", "docker", "-n", "1", "-k", "1",
        "-o", str(jobs),
        "--job-name", f"{arm}__{task}",
        "--ak", "disable_web_search=true",
        "--ae", "FACTORY_UNATTENDED=1",
        "--max-retries", "2",
        "--ak", f"version={claude_version}",
    ]


def trial_cost(job: Path) -> float:
    """USD already spent in one Harbor job, from the result events."""
    total = 0.0
    if not job.is_dir():
        return total
    for path in job.glob("*/agent/claude-code.txt"):
        events = summarize.stream_events(path)
        totals = summarize.session_totals([event for event in events if event.get("type") == "result"])
        total += float(totals.get("total_cost_usd") or 0)
    return total


def build_plan(
    shorts: list[str], catalog: list[str], kernel_text: str | None, machine: str,
    allow_emulation: bool, cap: float,
) -> dict:
    tasks = resolve_ids(shorts, catalog)
    platform, native = docker_platform(machine)
    emulated = False
    if allow_emulation and not native:
        platform, emulated = "linux/amd64", True
    locked = nft_fib_inet(kernel_text)
    network = "locked" if locked else "matched-command-log"
    model = harbor_model(pin("swe_pro_model"))
    claude_version = pin("swe_pro_claude_code")
    jobs = HERE / "jobs" / "phase1"
    commands = [
        harbor_command(task, arm, model, claude_version, jobs)
        for task in tasks for arm in ("baseline", "factory")
    ]
    reason = []
    if not locked:
        reason.append("kernel has no CONFIG_NFT_FIB_INET; network stays open with matched-command logging")
    if not native:
        reason.append(f"host {machine} is not native amd64")
    if emulated:
        reason.append("amd64 emulation was requested; this is not the exit run")
    return {
        "tasks": tasks,
        "shorts": shorts,
        "arms": ["baseline", "factory"],
        "model": model,
        "claude_version": claude_version,
        "trials": 1,
        "bash_default_timeout_ms": int(BASH_DEFAULT_TIMEOUT_MS),
        "network": network,
        "native_amd64": native and not emulated,
        "emulated": emulated,
        "platform": platform,
        "phase1_exit": locked and native and not emulated,
        "exit_reason": "; ".join(reason),
        "cost_cap_usd": cap,
        "commands": commands,
    }


def format_plan(plan: dict, spent: float, dry_run: bool) -> str:
    lines = [
        f"phase1 tasks: {len(plan['tasks'])}",
        f"arms: {' '.join(plan['arms'])}",
        f"model: {plan['model']}",
        f"claude_version: {plan['claude_version']}",
        f"trials: {plan['trials']}",
        f"bash_default_timeout_ms: {plan['bash_default_timeout_ms']}",
        f"network: {plan['network']}",
        f"native_amd64: {str(plan['native_amd64']).lower()}",
        f"emulated: {str(plan['emulated']).lower()}",
        f"platform: {plan['platform']}",
        f"phase1_exit: {str(plan['phase1_exit']).lower()}",
        f"cost_cap_usd: {plan['cost_cap_usd']:.2f}",
    ]
    if plan["exit_reason"]:
        lines.append(f"not the phase 1 exit: {plan['exit_reason']}")
    if dry_run:
        lines.append(f"running cost: ${spent:.2f} (dry-run, no trial started)")
    else:
        lines.append(f"running cost: ${spent:.2f} of ${plan['cost_cap_usd']:.2f} cap")
    lines.append("commands:")
    lines.extend(" ".join(cmd) for cmd in plan["commands"])
    return "\n".join(lines) + "\n"


def _copy_task(task: str, dest: Path, locked: bool) -> Path:
    if locked:
        src = run_swe_pro.VENDOR / "tasks" / task
        if not (src / "task.toml").is_file():
            raise SystemExit(f"unknown task {task}: no {src / 'task.toml'}")
        import shutil
        target = dest / task
        if target.exists():
            shutil.rmtree(target)
        shutil.copytree(src, target)
        return target
    return run_swe_pro.open_network_copy(task, dest)


def execute(plan: dict, cap: float) -> int:
    """Run the trials. Stops before a trial that would start at or over the cap."""
    env = dict(os.environ)
    bench = run_swe_pro.load_bench_run()
    if not bench.auth_vars(env):
        bench.load_dotenv_auth(ROOT / ".env", env)
    if not bench.auth_vars(env):
        raise SystemExit(f"set one of {bench.AUTH_ENV} in the shell or in {ROOT / '.env'}")
    harbor = HERE / ".venv" / "bin" / "harbor"
    if not harbor.is_file():
        raise SystemExit(f"missing {harbor}; see bench/swe-pro/README.md")
    env["DOCKER_DEFAULT_PLATFORM"] = plan["platform"]
    env["FACTORY_NATIVE_AMD64"] = "1" if plan["native_amd64"] else "0"
    env["PYTHONPATH"] = os.pathsep.join(filter(None, [str(HERE), env.get("PYTHONPATH")]))
    jobs = HERE / "jobs" / "phase1"
    tasks_root = jobs / "tasks"
    tasks_root.mkdir(parents=True, exist_ok=True)
    spent = 0.0
    print(format_plan(plan, spent, dry_run=False), flush=True)
    for task in plan["tasks"]:
        _copy_task(task, tasks_root, plan["network"] == "locked")
        for arm in plan["arms"]:
            if spent >= cap:
                print(f"stopping: running cost ${spent:.2f} has reached the ${cap:.2f} cap", flush=True)
                return 3
            job = jobs / f"{arm}__{task}"
            cmd = next(c for c in plan["commands"] if f"{arm}__{task}" in c)
            print(" ".join(cmd), flush=True)
            subprocess.run(cmd, env=env, cwd=HERE, check=False)
            subprocess.run([sys.executable, str(HERE / "regrade.py"), str(job)], env=env, check=False)
            spent += trial_cost(job)
            print(f"running cost: ${spent:.2f} of ${cap:.2f} cap", flush=True)
            if spent >= cap:
                print(f"stopping: running cost ${spent:.2f} has reached the ${cap:.2f} cap", flush=True)
                return 3
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Phase 1 SWE-Pro exit run (15 tasks, one trial per arm)")
    parser.add_argument("--dry-run", action="store_true", help="print the plan and the commands; start nothing")
    parser.add_argument("--ids", type=Path, default=DEFAULT_IDS, help="short or full task ids, one per line")
    parser.add_argument("--cost-cap", type=float, default=COST_CAP, help="stop before the next trial at this USD total")
    parser.add_argument("--allow-emulation", action="store_true", help="run amd64 under emulation; not the exit run")
    parser.add_argument("--kernel-config", type=Path, help="kernel config to read instead of the host (tests)")
    opts = parser.parse_args(argv)
    shorts = read_catalog(opts.ids) if opts.ids.is_file() else list(SHORT_IDS)
    catalog = read_catalog(CATALOG)
    if opts.kernel_config is not None:
        kernel = opts.kernel_config.read_text(encoding="utf-8")
    else:
        kernel = read_kernel_config()
    plan = build_plan(shorts, catalog, kernel, os.uname().machine, opts.allow_emulation, opts.cost_cap)
    if opts.dry_run:
        print(format_plan(plan, 0.0, dry_run=True), end="")
        return 0
    return execute(plan, opts.cost_cap)


if __name__ == "__main__":
    sys.exit(main())
