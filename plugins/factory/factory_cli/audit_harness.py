"""Harness facts (audit kind `harness`, C2): names and booleans only, never values.

Reads the project's `.claude/settings.json`, `.mcp.json` and whether `.claude/settings.local.json`
exists. Permission rules, hook commands and environment values are compared here, inside the
kernel; only key names, counts and yes/no answers leave it, so no secret a value holds can reach
the output.
"""

from __future__ import annotations

import fnmatch
import json
import subprocess
from pathlib import Path

from factory_cli import config
from factory_cli.common import Context, FactoryError

SETTINGS = ".claude/settings.json"
LOCAL = ".claude/settings.local.json"
MCP = ".mcp.json"


def _json(path: Path) -> tuple[dict | None, str | None]:
    if not path.is_file():
        return None, None
    try:
        doc = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return None, "does not parse"
    return (doc, None) if isinstance(doc, dict) else (None, "is not a JSON object")


def _rule_body(rule: str) -> str | None:
    if rule.startswith("Bash(") and rule.endswith(")"):
        return rule[5:-1]
    return None


def allowed(command: str, rules: list[str]) -> bool:
    """True when a Bash allow rule covers the command (exact, `prefix *`, `prefix:*` or a glob)."""
    for rule in rules:
        body = _rule_body(rule) if isinstance(rule, str) else None
        if body is None:
            continue
        if body == command or (body.endswith(":*") and command.startswith(body[:-2])):
            return True
        if "*" in body and fnmatch.fnmatchcase(command, body):
            return True
    return False


def _tracked(project: Path, rel: str) -> bool:
    try:
        out = subprocess.run(["git", "-C", str(project), "ls-files", "--", rel], capture_output=True, text=True, check=True)
    except (OSError, subprocess.CalledProcessError):
        return False
    return bool(out.stdout.strip())


def _checks(ctx: Context) -> dict[str, list[str]]:
    try:
        checks = config.load(ctx).get("checks", {})
    except FactoryError:
        return {"test": [], "lint": []}
    return {key: [c for c in checks.get(key, []) if isinstance(c, str)] for key in ("test", "lint")}


def _hooks(doc: dict) -> dict:
    hooks = doc.get("hooks") if isinstance(doc.get("hooks"), dict) else {}
    found = {}
    for event, groups in sorted(hooks.items()):
        commands = [h.get("command", "") for g in groups if isinstance(g, dict)
                    for h in g.get("hooks", []) if isinstance(h, dict)] if isinstance(groups, list) else []
        found[event] = {"count": len(commands), "mentions_factory": any("factory" in c for c in commands if isinstance(c, str))}
    return found


def _plugin_collisions(enabled: list[str]) -> list[str]:
    names: dict[str, int] = {}
    for key in enabled:
        bare = key.split("@", 1)[0]
        names[bare] = names.get(bare, 0) + 1
    return sorted(name for name, count in names.items() if count > 1)


def collect(ctx: Context) -> dict:
    project = ctx.project
    doc, problem = _json(project / SETTINGS)
    doc = doc or {}
    perms = doc.get("permissions") if isinstance(doc.get("permissions"), dict) else {}
    allow = [r for r in perms.get("allow", []) if isinstance(r, str)]
    deny = [r for r in perms.get("deny", []) if isinstance(r, str)]
    checks = _checks(ctx)
    not_allowed = [c for key in ("test", "lint") for c in checks[key] if not allowed(c, allow)]
    mcp, mcp_problem = _json(project / MCP)
    servers = sorted((mcp or {}).get("mcpServers", {}).keys()) if isinstance((mcp or {}).get("mcpServers"), dict) else []
    enabled_raw = doc.get("enabledPlugins")
    enabled = sorted(enabled_raw.keys()) if isinstance(enabled_raw, dict) else []
    env = doc.get("env")
    return {
        "settings": {"present": (project / SETTINGS).is_file(), "problem": problem, "keys": sorted(doc.keys())},
        "local_settings": {"present": (project / LOCAL).is_file(), "tracked": _tracked(project, LOCAL)},
        "permissions": {
            "allow_count": len(allow), "deny_count": len(deny), "ask_count": len(perms.get("ask", []) or []),
            "allows_factory": allowed("factory doctor", allow),
            "denies_factory": any("factory" in r for r in deny),
            "check_commands_not_allowed": not_allowed,
        },
        "hooks": _hooks(doc),
        "env_keys": sorted(env.keys()) if isinstance(env, dict) else [],
        "enabled_plugins": enabled,
        "plugin_name_collisions": _plugin_collisions(enabled),
        "mcp": {"present": (project / MCP).is_file(), "problem": mcp_problem, "servers": servers},
    }
