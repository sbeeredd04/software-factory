"""Static module check (ARCHITECTURE.md AD-3) and the R1 zero-core-diff property."""

from __future__ import annotations

import hashlib
import json
import shutil
from pathlib import Path

import pytest

from factory_cli import modules
from factory_cli.common import FactoryError
from conftest import REPO

FIXTURES = Path(__file__).resolve().parent / "fixtures" / "plugins"

BROKEN = [
    ("missing-dep", "missing_dependency", "toy-b"),
    ("cycle", "dependency_cycle", "toy-a"),
    ("name-mismatch", "name_mismatch", "toy-a"),
    ("version-mismatch", "version_mismatch", "toy-a"),
    ("missing-adds", "missing_adds_path", "toy-a"),
]


def tree_hashes(root: Path) -> dict[str, str]:
    return {
        str(path.relative_to(root)): hashlib.sha256(path.read_bytes()).hexdigest()
        for path in sorted(root.rglob("*")) if path.is_file()
    }


def write_json(path: Path, doc: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(doc, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def add_toy_module(root: Path, name: str, deps: list[str]) -> None:
    """Add a module the way a module author would: its own dir plus one marketplace line."""
    plugin = root / "plugins" / name
    write_json(plugin / ".claude-plugin" / "plugin.json",
               {"name": name, "version": "1.0.0", "dependencies": deps})
    write_json(plugin / "factory-module.json", {
        "schema": 1, "name": name, "version": "1.0.0",
        "adds": {"skills": [], "agents": ["agents/helper.md"], "hooks": [], "checks": []},
    })
    (plugin / "agents").mkdir()
    (plugin / "agents" / "helper.md").write_text("Toy agent.\n", encoding="utf-8")
    market_path = root / ".claude-plugin" / "marketplace.json"
    market = json.loads(market_path.read_text(encoding="utf-8"))
    market["plugins"].append({"name": name, "source": f"./plugins/{name}"})
    write_json(market_path, market)


def test_clean_marketplace_has_no_problems():
    result = modules.check(FIXTURES / "clean")
    assert result["problems"] == []


def test_clean_marketplace_lists_every_module():
    result = modules.check(FIXTURES / "clean")
    assert [m["name"] for m in result["modules"]] == ["factory", "toy-a", "toy-b"]


def test_dependencies_are_reported_by_name():
    result = modules.check(FIXTURES / "clean")
    toy_b = next(m for m in result["modules"] if m["name"] == "toy-b")
    assert toy_b["dependencies"] == ["factory", "toy-a"]


@pytest.mark.parametrize(("variant", "code", "plugin"), BROKEN)
def test_broken_variant_gives_exactly_its_problem(variant, code, plugin):
    problems = modules.check(FIXTURES / variant)["problems"]
    assert [(p["code"], p["plugin"]) for p in problems] == [(code, plugin)]


def test_cli_exits_zero_with_ok_false_on_problems(project, cli):
    code, data, _ = cli(project, "module", "check", "--root", str(FIXTURES / "cycle"))
    assert (code, data["ok"]) == (0, False)


def test_cli_reports_ok_on_clean(project, cli):
    code, data, _ = cli(project, "module", "check", "--root", str(FIXTURES / "clean"))
    assert (code, data["ok"]) == (0, True)


def test_cli_default_root_is_the_factory_marketplace(project, cli):
    code, data, _ = cli(project, "module", "check")
    assert (code, data["root"]) == (0, str(REPO.resolve()))


def test_missing_marketplace_is_refused(project, cli):
    code, data, _ = cli(project, "module", "check", "--root", str(project))
    assert (code, data["error"]["code"]) == (1, "missing_marketplace")


def test_unlisted_plugin_dir_is_a_problem(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    add_toy_module(root, "toy-c", ["factory"])
    market_path = root / ".claude-plugin" / "marketplace.json"
    market = json.loads(market_path.read_text(encoding="utf-8"))
    market["plugins"] = [p for p in market["plugins"] if p["name"] != "toy-c"]
    write_json(market_path, market)
    problems = modules.check(root)["problems"]
    assert [(p["code"], p["plugin"]) for p in problems] == [("unlisted_plugin", "toy-c")]


def test_listed_source_that_is_missing_is_a_problem(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    shutil.rmtree(root / "plugins" / "toy-b")
    problems = modules.check(root)["problems"]
    assert [(p["code"], p["plugin"]) for p in problems] == [("missing_plugin", "toy-b")]


def test_missing_manifest_is_a_problem(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    (root / "plugins" / "toy-b" / "factory-module.json").unlink()
    problems = modules.check(root)["problems"]
    assert [(p["code"], p["plugin"]) for p in problems] == [("missing_manifest", "toy-b")]


def test_corrupt_marketplace_is_refused(tmp_path):
    root = tmp_path / "market"
    (root / ".claude-plugin").mkdir(parents=True)
    (root / ".claude-plugin" / "marketplace.json").write_text("{", encoding="utf-8")
    with pytest.raises(FactoryError):
        modules.check(root)


def test_r1_adding_a_module_changes_no_core_file(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    core = root / "plugins" / "factory"
    before = tree_hashes(core)
    add_toy_module(root, "toy-c", ["factory", "toy-b"])
    result = modules.check(root)
    assert (result["problems"], tree_hashes(core)) == ([], before)


def test_r1_new_module_is_checked_like_the_others(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    add_toy_module(root, "toy-c", ["factory", "toy-b"])
    names = [m["name"] for m in modules.check(root)["modules"]]
    assert names == ["factory", "toy-a", "toy-b", "toy-c"]


def test_real_repo_marketplace_has_no_problems():
    result = modules.check(REPO)
    assert result["problems"] == []


def test_real_repo_lists_core_and_every_module():
    names = {m["name"] for m in modules.check(REPO)["modules"]}
    assert names == {"factory", "factory-ship", "factory-bugs", "factory-design"}


def test_marketplace_version_must_match_the_plugin(tmp_path):
    root = tmp_path / "market"
    shutil.copytree(FIXTURES / "clean", root)
    market_path = root / ".claude-plugin" / "marketplace.json"
    market = json.loads(market_path.read_text(encoding="utf-8"))
    market["plugins"][0]["version"] = "9.9.9"
    write_json(market_path, market)
    problems = modules.check(root)["problems"]
    assert [p["code"] for p in problems] == ["version_mismatch"]
