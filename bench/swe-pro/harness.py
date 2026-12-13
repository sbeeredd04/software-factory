"""Harness settings shared by both SWE-Pro arms. No Harbor import.

Both arms get the same values. A difference here would make the comparison about
the harness instead of the factory.
"""

from __future__ import annotations

import ipaddress
import shlex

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
# The only host the locked agent network may reach. Harbor allowlists it by TLS
# name; the container also needs a hosts pin because the lock drops UDP DNS.
API_HOST = "api.anthropic.com"
# The pinned session model (docs/factory-v2/VERSIONS.md). Every subagent in every arm is forced
# onto it: with FORCE on, Claude Code ignores agent-file models and per-call model choices
# (code.claude.com/docs/en/sub-agents.md, "Run every subagent on one model"; needs 2.1.257+).
# Built-in Explore keeps its own listed model in every arm alike.
SUBAGENT_MODEL = "claude-sonnet-5-5"


def bench_env() -> dict[str, str]:
    """Static, non-secret settings the trial's `claude` process must see. Identical for every arm.

    Harbor's ClaudeCode.run() builds the env of the main `claude -p` call itself, from auth and a
    few fixed keys; env passed to this harness's own setup calls never reaches it. Only the
    agent's `extra_env` does: Trial applies it as a scoped exec env that wins over per-call env
    (harbor environments/base.py, "persistent env < per-exec env < scoped env"). So the arms
    merge these values into `extra_env`. Run quality3-r1 predates this and ran on Claude Code's
    defaults (a 120 s Bash timeout, then a move to the background).

    Docs (code.claude.com/docs/en/env-vars): BASH_DEFAULT_TIMEOUT_MS is the default timeout of a
    foreground Bash command; BASH_MAX_TIMEOUT_MS caps what the model may request;
    CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1 stops the move of timed-out shell commands to the
    background. CLAUDE_CODE_SUBAGENT_MODEL with ..._FORCE=1 pins every subagent
    (code.claude.com/docs/en/sub-agents, "Run every subagent on one model").
    """
    return {
        "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS": "1",
        "BASH_DEFAULT_TIMEOUT_MS": BASH_DEFAULT_TIMEOUT_MS,
        "BASH_MAX_TIMEOUT_MS": BASH_MAX_TIMEOUT_MS,
        "FACTORY_STOP_LOG": STOP_LOG,
        "CLAUDE_CODE_SUBAGENT_MODEL": SUBAGENT_MODEL,
        "CLAUDE_CODE_SUBAGENT_MODEL_FORCE": "1",
    }


def claude_env(auth: dict[str, str], config_dir: str) -> dict[str, str]:
    """Environment for the harness's own setup calls. Identical for every arm."""
    return {
        **auth,
        "CLAUDE_CONFIG_DIR": config_dir,
        "IS_SANDBOX": "1",
        "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC": "1",
        **bench_env(),
    }


def hosts_entries(ips: list[str], hostname: str = API_HOST) -> list[str]:
    """`ip hostname` lines. Rejects anything that is not an IP, so the pin cannot hide a lookup."""
    entries = []
    for raw in ips:
        text = str(ipaddress.ip_address(raw.strip()))
        line = f"{text} {hostname}"
        if line not in entries:
            entries.append(line)
    return entries


def pin_hosts_command(entries: list[str], hostname: str = API_HOST) -> str:
    """Replace any previous pin for hostname, then append the new lines. Root, no DNS."""
    if not entries:
        raise ValueError("no hosts entries to pin")
    pattern = shlex.quote(f" {hostname}$")
    body = "\n".join(entries) + "\n"
    return (
        "tmp=$(mktemp) && "
        f"grep -v -e {pattern} /etc/hosts > \"$tmp\" || true; "
        f"printf %s {shlex.quote(body)} >> \"$tmp\" && "
        "cat \"$tmp\" > /etc/hosts && rm -f \"$tmp\""
    )


def merge_stop_hook(settings: dict, command: str = STOP_HOOK_COMMAND) -> dict:
    """Add the Stop hook once. A second copy would spend the block cap twice."""
    hooks = settings.setdefault("hooks", {})
    stop = hooks.setdefault("Stop", [])
    entry = {"hooks": [{"type": "command", "command": command}]}
    if entry not in stop:
        stop.append(entry)
    return settings
