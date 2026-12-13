"""Static module check (ARCHITECTURE.md AD-3): `factory module check [--root DIR]`.

Reads a marketplace root (the directory holding .claude-plugin/marketplace.json)
and validates every plugin it lists, plus any plugin directory it fails to list.
Problems are reported, never raised: the command exits 0 with "ok": false.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from factory_cli.common import Context, FactoryError, read_json

MARKETPLACE = Path(".claude-plugin") / "marketplace.json"
PLUGIN_JSON = Path(".claude-plugin") / "plugin.json"
MODULE_JSON = "factory-module.json"
ADDS_KINDS = ("skills", "agents", "hooks", "checks")


def _problem(code: str, plugin: str, message: str) -> dict:
    return {"code": code, "plugin": plugin, "message": message}


def _read_object(path: Path) -> dict | None:
    """A JSON object from disk, or None when the file is missing or not an object."""
    if not path.is_file():
        return None
    try:
        doc = read_json(path)
    except FactoryError:
        return None
    return doc if isinstance(doc, dict) else None


def _dependency_names(plugin_json: dict) -> list[str]:
    """Dependency names; each entry is a bare string or an object with "name"."""
    deps = plugin_json.get("dependencies") or []
    names: list[str] = []
    for dep in deps if isinstance(deps, list) else []:
        if isinstance(dep, str):
            names.append(dep)
        elif isinstance(dep, dict) and isinstance(dep.get("name"), str):
            names.append(dep["name"])
    return names


def _load_marketplace(root: Path) -> list[dict]:
    path = root / MARKETPLACE
    if not path.is_file():
        raise FactoryError("missing_marketplace", f"no {MARKETPLACE} under {root}")
    doc = read_json(path)
    plugins = doc.get("plugins") if isinstance(doc, dict) else None
    if not isinstance(plugins, list):
        raise FactoryError("corrupt_marketplace", f"{path} has no plugins list")
    return [entry for entry in plugins if isinstance(entry, dict)]


def _check_manifests(name: str, plugin_dir: Path, listed_version: object,
                     problems: list[dict]) -> dict | None:
    """Names and versions agree across plugin.json, the manifest and the marketplace
    (the marketplace version only when its entry gives one)."""
    plugin_json = _read_object(plugin_dir / PLUGIN_JSON)
    manifest = _read_object(plugin_dir / MODULE_JSON)
    if plugin_json is None:
        problems.append(_problem("missing_plugin_json", name, f"{PLUGIN_JSON} missing or invalid"))
    if manifest is None:
        problems.append(_problem("missing_manifest", name, f"{MODULE_JSON} missing or invalid"))
    if plugin_json is None or manifest is None:
        return None
    names = {"marketplace": name, "plugin.json": plugin_json.get("name"), MODULE_JSON: manifest.get("name")}
    if len(set(names.values())) != 1:
        problems.append(_problem("name_mismatch", name, f"names disagree: {names}"))
    versions = {"plugin.json": plugin_json.get("version"), MODULE_JSON: manifest.get("version")}
    if listed_version is not None:
        versions["marketplace"] = listed_version
    if len(set(versions.values())) != 1:
        problems.append(_problem("version_mismatch", name, f"versions disagree: {versions}"))
    _check_adds(name, plugin_dir, manifest, problems)
    return {
        "name": name,
        "version": manifest.get("version"),
        "path": str(plugin_dir),
        "dependencies": _dependency_names(plugin_json),
    }


def _check_adds(name: str, plugin_dir: Path, manifest: dict, problems: list[dict]) -> None:
    """Every path a manifest declares under "adds" exists relative to the plugin."""
    adds = manifest.get("adds") or {}
    if not isinstance(adds, dict):
        problems.append(_problem("corrupt_manifest", name, "adds is not an object"))
        return
    for kind in ADDS_KINDS:
        paths = adds.get(kind) or []
        for rel in paths if isinstance(paths, list) else [paths]:
            if not isinstance(rel, str) or not (plugin_dir / rel).exists():
                message = f"adds.{kind} path {rel!r} does not exist"
                problems.append(_problem("missing_adds_path", name, message))


def _check_listing(root: Path, entries: list[dict], problems: list[dict]) -> list[tuple[str, Path, object]]:
    """Resolve marketplace entries to directories; flag missing and unlisted plugin dirs."""
    resolved: list[tuple[str, Path, object]] = []
    for entry in entries:
        name, source = entry.get("name"), entry.get("source")
        if not isinstance(name, str) or not isinstance(source, str):
            message = "entry needs a name and a relative source"
            problems.append(_problem("corrupt_marketplace", str(name), message))
            continue
        plugin_dir = (root / source).resolve()
        if not plugin_dir.is_dir():
            problems.append(_problem("missing_plugin", name, f"source {source} is not a directory"))
            continue
        resolved.append((name, plugin_dir, entry.get("version")))
    listed = {path for _, path, _ in resolved}
    plugins_dir = root / "plugins"
    if plugins_dir.is_dir():
        for child in sorted(plugins_dir.iterdir()):
            if (child / PLUGIN_JSON).is_file() and child.resolve() not in listed:
                message = f"plugins/{child.name} is not in the marketplace"
                problems.append(_problem("unlisted_plugin", child.name, message))
    return resolved


def _find_cycles(graph: dict[str, list[str]]) -> list[list[str]]:
    """Each distinct dependency cycle once, rotated to start at its smallest name."""
    cycles: set[tuple[str, ...]] = set()
    done: set[str] = set()

    def visit(node: str, stack: list[str]) -> None:
        if node in stack:
            cycle = stack[stack.index(node):]
            start = cycle.index(min(cycle))
            cycles.add(tuple(cycle[start:] + cycle[:start]))
            return
        if node in done:
            return
        for dep in graph.get(node, []):
            visit(dep, [*stack, node])
        done.add(node)

    for node in sorted(graph):
        visit(node, [])
    return [list(cycle) for cycle in sorted(cycles)]


def _check_dependencies(modules: list[dict], problems: list[dict]) -> None:
    """Every dependency is listed in the marketplace, and none form a cycle."""
    known = {module["name"] for module in modules}
    graph: dict[str, list[str]] = {}
    for module in modules:
        for dep in module["dependencies"]:
            if dep not in known:
                message = f"depends on {dep}, which the marketplace does not provide"
                problems.append(_problem("missing_dependency", module["name"], message))
        graph[module["name"]] = [dep for dep in module["dependencies"] if dep in known]
    for cycle in _find_cycles(graph):
        path = " -> ".join([*cycle, cycle[0]])
        problems.append(_problem("dependency_cycle", cycle[0], f"dependency cycle: {path}"))


def check(root: Path) -> dict:
    """Validate every plugin under a marketplace root. Returns {modules, problems}."""
    root = root.resolve()
    problems: list[dict] = []
    modules: list[dict] = []
    for name, plugin_dir, listed_version in _check_listing(root, _load_marketplace(root), problems):
        module = _check_manifests(name, plugin_dir, listed_version, problems)
        if module is not None:
            modules.append(module)
    _check_dependencies(modules, problems)
    return {"modules": modules, "problems": problems}


def _handle_check(args: argparse.Namespace, ctx: Context) -> dict:
    root = Path(args.root) if args.root else ctx.plugin_root.parent.parent
    result = check(root)
    return {"ok": not result["problems"], "root": str(root.resolve()), **result}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `module check [--root DIR]`."""
    module = sub.add_parser("module", help="module plugin commands")
    module_sub = module.add_subparsers(dest="module_command")
    check_parser = module_sub.add_parser("check", help="static manifest check (AD-3)")
    check_parser.add_argument("--root", help="marketplace root (default: the factory's own marketplace)")
    check_parser.set_defaults(func=_handle_check)
