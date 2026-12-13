"""Effective config: defaults overlaid by .factory/overrides.toml (ARCHITECTURE.md AD-5, R3)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest

from conftest import PLUGIN
from factory_cli import config
from factory_cli.common import Context, FactoryError


def write_overrides(project: Path, text: str) -> Path:
    path = project / ".factory" / "overrides.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")
    return path


def test_no_overrides_file_gives_defaults(project, cli):
    code, data, _ = cli(project, "config", "get", "run.max_attempts")
    assert (code, data) == (0, {"value": 3, "unknown_keys": []})


def test_override_scalar_wins(project, cli):
    write_overrides(project, "[run]\nmax_attempts = 7\n")
    code, data, _ = cli(project, "config", "get", "run.max_attempts")
    assert (code, data["value"]) == (0, 7)


def test_nested_merge_keeps_sibling_defaults(project, cli):
    write_overrides(project, "[tier]\nhigh_lines = 900\n")
    code, data, _ = cli(project, "config", "show")
    assert code == 0
    assert data["config"]["tier"]["high_lines"] == 900
    assert data["config"]["tier"]["medium_lines"] == 150
    assert data["config"]["run"]["max_attempts"] == 3


def test_override_list_replaces_not_appends(project, cli):
    write_overrides(project, '[checks]\ntest = ["pytest -q"]\n')
    _, data, _ = cli(project, "config", "get", "checks.test")
    assert data["value"] == ["pytest -q"]


def test_unknown_keys_reported_and_kept(project, cli):
    write_overrides(project, "custom = 1\n[run]\nmystery = true\n[extra]\nx = 2\n")
    code, data, _ = cli(project, "config", "show")
    assert code == 0
    assert data["unknown_keys"] == ["custom", "extra", "run.mystery"]
    assert data["config"]["run"]["mystery"] is True
    assert data["config"]["extra"] == {"x": 2}


def test_unknown_keys_on_get(project, cli):
    write_overrides(project, "[run]\nmystery = 1\n")
    _, data, _ = cli(project, "config", "get", "run.mystery")
    assert data == {"value": 1, "unknown_keys": ["run.mystery"]}


def test_corrupt_toml_refused(project, cli):
    write_overrides(project, "[run\nmax_attempts = \n")
    code, data, _ = cli(project, "config", "show")
    assert code == 1
    assert data["error"]["code"] == "corrupt_config"


def test_missing_key_refused(project, cli):
    code, data, _ = cli(project, "config", "get", "run.nope")
    assert (code, data["error"]["code"]) == (1, "not_found")


def test_get_without_key_is_usage_error(project, cli):
    code, data, _ = cli(project, "config", "get")
    assert (code, data["error"]["code"]) == (2, "usage")


@pytest.fixture
def plugin_copy(tmp_path: Path) -> Path:
    root = tmp_path / "plugin"
    root.mkdir()
    shutil.copy(PLUGIN / "defaults.toml", root / "defaults.toml")
    return root


def test_defaults_update_keeps_overrides_and_their_value(project, plugin_copy):
    """R3: a plugin update changes defaults; overrides stay byte-identical and still win."""
    overrides = write_overrides(project, "# mine\n[run]\nmax_attempts = 9\n")
    before = overrides.read_bytes()
    ctx = Context(project=project, plugin_root=plugin_copy)
    assert config.load(ctx)["run"]["max_attempts"] == 9

    defaults_file = plugin_copy / "defaults.toml"
    updated = defaults_file.read_text(encoding="utf-8").replace(
        "max_attempts = 3", "max_attempts = 5",
    ) + "\n[newarea]\nflag = true\n"
    defaults_file.write_text(updated, encoding="utf-8")

    effective = config.load(ctx)
    assert overrides.read_bytes() == before
    assert effective["run"]["max_attempts"] == 9
    assert effective["newarea"] == {"flag": True}
    assert config.defaults(ctx)["run"]["max_attempts"] == 5


def test_api_corrupt_overrides_raise(project):
    write_overrides(project, "not = = toml\n")
    ctx = Context(project=project, plugin_root=PLUGIN)
    with pytest.raises(FactoryError) as excinfo:
        config.load(ctx)
    assert excinfo.value.code == "corrupt_config"


def test_deep_merge_does_not_mutate_inputs():
    base = {"a": {"b": 1, "c": [1]}}
    top = {"a": {"b": 2}}
    merged = config.deep_merge(base, top)
    assert merged == {"a": {"b": 2, "c": [1]}}
    assert base == {"a": {"b": 1, "c": [1]}}
