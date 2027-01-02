"""Effective config: plugin defaults deep-merged with project overrides (ARCHITECTURE.md AD-5, R3).

Tables merge key by key; lists and scalars in overrides replace the default.
Unknown override keys are kept and reported, never dropped.
"""

from __future__ import annotations

import argparse
import copy
import tomllib
from pathlib import Path
from typing import Any

from factory_cli import override_checks
from factory_cli.common import Context, FactoryError

DEFAULTS_FILE = "defaults.toml"
OVERRIDES_FILE = "overrides.toml"
GRANTS_FILE = "authority.toml"  # the director's file (director.py)


def _read_toml(path: Path) -> dict:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except tomllib.TOMLDecodeError as exc:
        raise FactoryError("corrupt_config", f"{path} is not valid TOML: {exc}") from exc
    except UnicodeDecodeError as exc:
        raise FactoryError("corrupt_config", f"{path} is not valid UTF-8: {exc}") from exc


def defaults_path(ctx: Context) -> Path:
    return ctx.plugin_root / DEFAULTS_FILE


def overrides_path(ctx: Context) -> Path:
    return ctx.state / OVERRIDES_FILE


def defaults(ctx: Context) -> dict:
    """The plugin's shipped defaults."""
    path = defaults_path(ctx)
    if not path.is_file():
        raise FactoryError("missing_file", f"{path} does not exist")
    return _read_toml(path)


def overrides(ctx: Context) -> dict:
    """The project's overrides; an absent file means no overrides."""
    path = overrides_path(ctx)
    if not path.is_file():
        return {}
    return _read_toml(path)


def deep_merge(base: dict, top: dict) -> dict:
    """Return base overlaid by top: dicts merge per key, anything else replaces."""
    merged = copy.deepcopy(base)
    for key, value in top.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = deep_merge(merged[key], value)
        else:
            merged[key] = copy.deepcopy(value)
    return merged


def load(ctx: Context) -> dict:
    """Effective config for the project.

    run.integration_branch is the branch the guard protects and land merges into, so it comes
    only from the director's .factory/authority.toml ([run] integration_branch) or the defaults,
    never from overrides.toml, which the agent can reach (factory config set-checks).
    An unreadable authority.toml leaves it None: no branch is safe to assume, so the guard treats
    every branch as the integration branch and land refuses (integration_branch())."""
    base = defaults(ctx)
    merged = deep_merge(base, overrides(ctx))
    try:
        director_run = director_table(ctx).get("run")
        fallback = (base.get("run") or {}).get("integration_branch")
    except FactoryError:
        director_run, fallback = None, None
    branch = director_run.get("integration_branch") if isinstance(director_run, dict) else None
    if isinstance(merged.get("run"), dict):
        merged["run"]["integration_branch"] = branch if isinstance(branch, str) and branch else fallback
    return merged


def director_table(ctx: Context) -> dict:
    """The director's .factory/authority.toml; {} when absent. A corrupt file raises corrupt_config."""
    path = ctx.state / GRANTS_FILE
    return _read_toml(path) if path.is_file() else {}


def ignored_integration_branch(ctx: Context) -> str | None:
    """The run.integration_branch overrides.toml sets, when authority.toml sets none and it differs from
    the branch in effect: the project meant another branch than the one the guard and land use."""
    run = overrides(ctx).get("run")
    wanted = run.get("integration_branch") if isinstance(run, dict) else None
    try:
        director_run = director_table(ctx).get("run")
    except FactoryError:
        return None  # reported as corrupt_grants
    if isinstance(director_run, dict) and director_run.get("integration_branch"):
        return None
    effective = load(ctx)["run"].get("integration_branch")
    return wanted if isinstance(wanted, str) and wanted and wanted != effective else None


def integration_branch(ctx: Context) -> str:
    """run.integration_branch, refused when the director's file cannot be read."""
    branch = load(ctx)["run"].get("integration_branch")
    if not isinstance(branch, str) or not branch:
        raise FactoryError("corrupt_grants", f".factory/{GRANTS_FILE} is unreadable, so the integration branch is "
                           "unknown; park the run: the file is the director's to fix")
    return branch


def _unknown(base: dict, top: dict, prefix: str) -> list[str]:
    found: list[str] = []
    for key, value in top.items():
        dotted = f"{prefix}{key}"
        if key not in base:
            found.append(dotted)
        elif isinstance(value, dict) and isinstance(base[key], dict):
            found.extend(_unknown(base[key], value, f"{dotted}."))
    return found


def unknown_keys(ctx: Context) -> list[str]:
    """Dotted keys present in overrides but not in defaults, sorted."""
    return sorted(_unknown(defaults(ctx), overrides(ctx), ""))


def lookup(config: dict, key: str) -> Any:
    """Resolve a dotted key; raise not_found when any segment is missing."""
    node: Any = config
    for part in key.split("."):
        if not isinstance(node, dict) or part not in node:
            raise FactoryError("not_found", f"config key '{key}' is not set")
        node = node[part]
    return node


def _show(args: argparse.Namespace, ctx: Context) -> dict:
    return {"config": load(ctx), "unknown_keys": unknown_keys(ctx)}


def _get(args: argparse.Namespace, ctx: Context) -> dict:
    return {"value": lookup(load(ctx), args.key), "unknown_keys": unknown_keys(ctx)}


def _set_checks(args: argparse.Namespace, ctx: Context) -> dict:
    from factory_cli import setup_commit  # it imports this module

    path = overrides_path(ctx)
    new = "" if path.is_file() else setup_commit.record(ctx).lstrip()  # setup leaves the file as it finds it
    from factory_cli import intent
    with intent.rule_lock(ctx):
        return override_checks.set_checks(ctx, path, args.test, args.lint, new)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `config show`, `config get KEY` and `config set-checks`."""
    parser = sub.add_parser("config", help="read settings with config show or config get KEY")
    config_sub = parser.add_subparsers(dest="config_command", required=True)
    show = config_sub.add_parser("show", help="print the effective config")
    show.set_defaults(func=_show)
    get = config_sub.add_parser("get", help="print one dotted key")
    get.add_argument("key", help="dotted key, for example run.max_attempts")
    get.set_defaults(func=_get)
    checks = config_sub.add_parser(
        "set-checks", help="rewrite only [checks] in .factory/overrides.toml; a flag not given keeps its value",
    )
    checks.add_argument("--test", action="append", metavar="CMD", help="a test command; repeat for more")
    checks.add_argument("--lint", action="append", metavar="CMD", help="a lint command; repeat for more")
    checks.set_defaults(func=_set_checks)
