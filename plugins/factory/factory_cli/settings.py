"""The project's .claude/settings.json: the permission profile and exact merge records
(SPINE AD-11). Setup only adds entries and records them, so repair and uninstall are exact.
"""

from __future__ import annotations

import copy
import json
import re
from pathlib import Path
from typing import Any

from factory_cli.common import Context, FactoryError, atomic_write

MARKETPLACE_NAME = "software-factory"
PLUGIN_KEY = f"factory@{MARKETPLACE_NAME}"
SETTINGS_DIR = ".claude"
SETTINGS_REL = f"{SETTINGS_DIR}/settings.json"
ENTRY_KEYS = ("allow", "deny", "extraKnownMarketplaces", "enabledPlugins")
_BROAD_BASH = re.compile(r"Bash\(\s*[*:\s]*\)")


def settings_path(ctx: Context) -> Path:
    return ctx.project / SETTINGS_REL


def read_settings(ctx: Context) -> tuple[dict | None, str]:
    """(parsed settings or None when absent, raw text). Bad JSON raises corrupt_config."""
    path = settings_path(ctx)
    if not path.is_file():
        return None, ""
    raw = path.read_text(encoding="utf-8")
    try:
        doc = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise FactoryError("corrupt_config", f"{SETTINGS_REL} is not valid JSON: {exc}") from exc
    if not isinstance(doc, dict):
        raise FactoryError("corrupt_config", f"{SETTINGS_REL} is not a JSON object")
    return doc, raw


def _indent_of(raw: str) -> int | str:
    for line in raw.splitlines()[1:]:
        if line.startswith("\t"):
            return "\t"
        stripped = line.lstrip(" ")
        if stripped and len(stripped) < len(line):
            return len(line) - len(stripped)
    return 2


def write_settings(ctx: Context, doc: dict, raw: str) -> None:
    """Write in the file's own indent; keep key order and the trailing-newline choice."""
    text = json.dumps(doc, indent=_indent_of(raw), ensure_ascii=False)
    atomic_write(settings_path(ctx), text + ("\n" if not raw or raw.endswith("\n") else ""))


def check_commands(checks: dict, key: str) -> list[str]:
    value = checks.get(key, [])
    value = [value] if isinstance(value, str) else value
    if not isinstance(value, list) or not all(isinstance(cmd, str) for cmd in value):
        raise FactoryError("corrupt_config", f"checks.{key} must be a list of command strings")
    return value


def _rules(perms: object, key: str) -> list[str]:
    value = perms.get(key, []) if isinstance(perms, dict) else []
    if not isinstance(value, list) or not all(isinstance(rule, str) for rule in value):
        raise FactoryError("corrupt_config", f"permissions.{key} must be a list of rule strings")
    return value


def broad_rules(rules: list[str]) -> list[str]:
    """Allow rules that open every Bash command: bare Bash, Bash(*) and wildcard forms."""
    return [rule for rule in rules if rule.strip() in ("*", "Bash") or _BROAD_BASH.fullmatch(rule.strip())]


def project_allow(cfg: dict, shipped: dict) -> list[str]:
    """Allow rules the project adds: override allow rules not shipped, plus the check commands."""
    checks = cfg.get("checks", {})
    commands = [cmd for key in ("test", "lint", "types") for cmd in check_commands(checks, key)]
    extra = [rule for rule in _rules(cfg.get("permissions", {}), "allow") if rule not in _rules(shipped, "allow")]
    return [*extra, *(f"Bash({cmd})" for cmd in commands)]


def wanted_settings(base: dict, cfg: dict, repo: str) -> dict:
    """What the permission profile needs in settings.json (AD-11).

    base is the shipped defaults, cfg the effective config. Every shipped allow and deny
    rule is kept: overrides may add rules but never remove one, and an added allow rule
    that opens all of Bash is refused.
    """
    shipped = base.get("permissions", {})
    added = project_allow(cfg, shipped)
    broad = broad_rules(added)
    if broad:
        raise FactoryError("unsafe_permission", f"overrides would allow every Bash command ({', '.join(broad)}); "
                           "list each command exactly in [checks] or [permissions] allow instead")
    deny = [*_rules(shipped, "deny"), *_rules(cfg.get("permissions", {}), "deny")]
    return {
        "allow": list(dict.fromkeys([*_rules(shipped, "allow"), *added])),
        "deny": list(dict.fromkeys(deny)),
        "extraKnownMarketplaces": {MARKETPLACE_NAME: {"source": {"source": "github", "repo": repo}}},
        "enabledPlugins": {PLUGIN_KEY: True},
    }


def check_not_user_level(ctx: Context) -> None:
    """Refuse when the project's settings file is the user-level ~/.claude/settings.json."""
    try:
        user = (Path.home() / SETTINGS_REL).resolve()
    except RuntimeError:
        return
    if settings_path(ctx).resolve() == user:
        raise FactoryError("user_settings", f"the project {ctx.project} is the home directory, so its "
                           f"{SETTINGS_REL} is the user-level settings file, which the factory never writes; "
                           "pass --project pointing at the repository")


def _container(doc: dict, dotted: str, kind: type, created: list[str]) -> Any:
    """Return doc[a][b] for "a.b", creating missing levels and noting them."""
    node = doc
    parts = dotted.split(".")
    for depth, part in enumerate(parts):
        last = depth == len(parts) - 1
        if part not in node:
            node[part] = kind() if last else {}
            created.append(".".join(parts[: depth + 1]))
        node = node[part]
        if not isinstance(node, kind if last else dict):
            raise FactoryError("corrupt_config", f"{SETTINGS_REL} key {dotted} has the wrong type")
    return node


def merge_settings(doc: dict, want: dict) -> dict:
    """Add missing entries to doc in place; return exactly what was added."""
    added: dict[str, Any] = {"created": []}
    for key in ("allow", "deny"):
        target = _container(doc, f"permissions.{key}", list, added["created"])
        new = [rule for rule in want[key] if rule not in target]
        target.extend(new)
        added[key] = new
    for key in ("extraKnownMarketplaces", "enabledPlugins"):
        target = _container(doc, key, dict, added["created"])
        new = {name: value for name, value in want[key].items() if name not in target}
        target.update(copy.deepcopy(new))
        added[key] = new
    return added


def plan_settings(ctx: Context, want: dict) -> tuple[dict, str, dict]:
    """Merge into a copy; raises before anything is written. Returns (doc, raw, added)."""
    doc, raw = read_settings(ctx)
    merged = copy.deepcopy(doc) if doc is not None else {}
    added = merge_settings(merged, want)
    if doc is None:
        added["created"].insert(0, SETTINGS_REL)
        if not (ctx.project / SETTINGS_DIR).exists():
            added["created"].insert(0, f"{SETTINGS_DIR}/")
    return merged, raw, added


def _holds(doc: dict, dotted: str) -> bool:
    node: Any = doc
    for part in dotted.split("."):
        if not isinstance(node, dict) or part not in node:
            return False
        node = node[part]
    return True


def still_present(old: dict, doc: dict | None) -> dict:
    """The part of a previous settings_added record that settings.json still holds."""
    doc = doc or {}
    perms = doc.get("permissions") if isinstance(doc.get("permissions"), dict) else {}
    kept: dict[str, Any] = {key: [r for r in old.get(key, []) if r in (perms.get(key) or [])]
                            for key in ("allow", "deny")}
    for key in ("extraKnownMarketplaces", "enabledPlugins"):
        table = doc.get(key) if isinstance(doc.get(key), dict) else {}
        kept[key] = {n: v for n, v in old.get(key, {}).items() if table.get(n) == v}
    files = (SETTINGS_REL, f"{SETTINGS_DIR}/")
    kept["created"] = [c for c in old.get("created", []) if (c in files and doc) or _holds(doc, c)]
    return kept


def union(old: dict, new: dict) -> dict:
    out: dict[str, Any] = {}
    for key in ("created", "allow", "deny"):
        out[key] = list(dict.fromkeys([*old.get(key, []), *new.get(key, [])]))
    for key in ("extraKnownMarketplaces", "enabledPlugins"):
        out[key] = {**old.get(key, {}), **new.get(key, {})}
    return out


def drop_created(doc: dict, created: list[str]) -> list[str]:
    """Remove settings containers setup created, deepest first, only when now empty."""
    dropped: list[str] = []
    keys = [c for c in created if c not in (SETTINGS_REL, f"{SETTINGS_DIR}/")]
    for dotted in sorted(keys, key=lambda c: -c.count(".")):
        *parents, leaf = dotted.split(".")
        node: Any = doc
        for part in parents:
            node = node.get(part) if isinstance(node, dict) else None
        if isinstance(node, dict) and leaf in node and node[leaf] in ({}, []):
            del node[leaf]
            dropped.append(dotted)
    return dropped


def strip_entries(doc: dict, added: dict) -> dict:
    """Remove the recorded entries still present (with the recorded value); return them."""
    removed = {key: value for key, value in still_present(added, doc).items() if key != "created"}
    for key in ("allow", "deny"):
        if removed[key]:
            doc["permissions"][key][:] = [r for r in doc["permissions"][key] if r not in removed[key]]
    for key in ("extraKnownMarketplaces", "enabledPlugins"):
        for name in removed[key]:
            del doc[key][name]
    return removed
