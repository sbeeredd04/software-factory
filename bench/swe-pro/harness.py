"""Harness settings shared by both SWE-Pro arms. No Harbor import.

Both arms get the same values. A difference here would make the comparison about
the harness instead of the factory.
"""

from __future__ import annotations

# 25 minutes. Claude Code's default bash timeout is 2 minutes (120000 ms), and the
# maximum the model can request is 10 minutes (600000 ms). A command that hits its
# timeout is moved to the background, and `claude -p` can then exit while it is
# still running. `factory verify` keeps each example under 60 seconds and each
# project check under 15 minutes (checks.timeout_seconds). 25 minutes lets that
# one blocking call finish in the foreground, including a cold native build, and
# still ends a hung command. DEFAULT and MAX are the same so a call cannot raise
# the timeout past the number recorded in bench-meta.json.
BASH_DEFAULT_TIMEOUT_MS = "1500000"
BASH_MAX_TIMEOUT_MS = "1500000"
STOP_LOG = "/tmp/factory-stop-hook.jsonl"
STOP_HOOK_PATH = "/opt/factory-harness/stop_hook.py"
STOP_HOOK_COMMAND = f"python3 {STOP_HOOK_PATH}"


def claude_env(auth: dict[str, str], config_dir: str) -> dict[str, str]:
    """Environment for one Claude Code trial. Identical for baseline and factory."""
    return {
        **auth,
        "CLAUDE_CONFIG_DIR": config_dir,
        "IS_SANDBOX": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
        "BASH_DEFAULT_TIMEOUT_MS": BASH_DEFAULT_TIMEOUT_MS,
        "BASH_MAX_TIMEOUT_MS": BASH_MAX_TIMEOUT_MS,
        "FACTORY_STOP_LOG": STOP_LOG,
    }


def merge_stop_hook(settings: dict, command: str = STOP_HOOK_COMMAND) -> dict:
    """Add the Stop hook once. A second copy would spend the block cap twice."""
    hooks = settings.setdefault("hooks", {})
    stop = hooks.setdefault("Stop", [])
    entry = {"hooks": [{"type": "command", "command": command}]}
    if entry not in stop:
        stop.append(entry)
    return settings
