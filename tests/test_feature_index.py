"""Live checkout line accounting without running or displaying project code."""
from __future__ import annotations

import json
import os

import pytest

from conftest import PLUGIN, git
from factory_cli import feature_index, feature_select, features
from factory_cli.common import Context, FactoryError


def test_working_files_are_counted_once_and_refresh_without_persisting(project):
    ctx = Context(project, PLUGIN)
    assert feature_index.inventory(ctx)["coverage_gaps"]["empty_map"]
    source = project / "src"
    source.mkdir()
    changed = source / "cost.py"
    changed.write_text("amount = 0\n")
    git(project, "add", "src")
    changed.write_bytes(b"@cached\r\nclass Cart:\r\n    async def cost(self):\r\n        return 11")
    (source / "notes.md").write_text("word\rnext\n")
    (source / "empty").touch()
    features.add(ctx, "cost", {"title": "Cost", "files": ["./src/*.py", "src/cost.py"], "writes": ["amount"]})
    features.add(ctx, "view", {"title": "View", "files": ["src/"], "reads": ["amount", "outside"],
                              "status": "verified", "tests": ["do-not-execute"]})
    before = git(project, "status", "--short", "-uall")
    saved = features.map_path(ctx).read_bytes()
    summary = feature_index.inventory(ctx)
    assert summary["files"] == {}
    assert summary["gaps"]["ambiguous"] == ["src/cost.py"]
    assert summary["counts"]["ambiguous_lines"] == 4
    assert summary["counts"]["mapped_lines"] == 2
    assert summary["coverage_gaps"]["reads_without_writer"] == {"view": ["outside"]}
    assert summary["coverage_gaps"]["without_tests"] == ["cost"]
    one = feature_index.inventory(ctx, ["./src/cost.py"])
    row = one["files"]["src/cost.py"]
    assert row["source"] == "tracked" and row["kind"] == "text" and row["owners"] == ["cost", "view"]
    assert row["range"] == [1, 4] and row["lines"] == 4 and row["symbol_status"] == "parsed"
    assert row["symbols"] == [{"name": "Cart", "kind": "ClassDef", "start": 1, "end": 4},
                              {"name": "cost", "kind": "AsyncFunctionDef", "start": 3, "end": 4}]
    assert "return 11" not in json.dumps(one) and "do-not-execute" not in json.dumps(one)
    data = feature_index.inventory(ctx, all_files=True)
    assert data["counts"] == one["counts"] == summary["counts"]
    assert data["counts"]["files"] == len(data["files"])
    assert data["counts"]["lines"] == sum(row["lines"] for row in data["files"].values())
    assert data["files"]["src/notes.md"]["source"] == "untracked"
    assert data["files"]["src/empty"]["range"] == [] and data["files"]["src/empty"]["lines"] == 0
    for path, item in data["files"].items():
        assert item["owners"] == feature_select.select(features.load(ctx), [path])["touched"]
    assert git(project, "status", "--short", "-uall") == before
    assert features.map_path(ctx).read_bytes() == saved
    changed.unlink()
    after = feature_index.inventory(ctx, ["src/cost.py"])
    assert after["files"]["src/cost.py"]["kind"] == "missing"
    assert after["stale"] == {"cost": ["./src/*.py", "src/cost.py"]}
    assert after["counts"]["ambiguous_lines"] == 0 and after["counts"]["missing"] == 1


def test_opaque_or_unparseable_content_and_large_sources_are_honest(project, monkeypatch):
    (project / "opaque").write_bytes(b"A\x00B")
    (project / "other").write_bytes(b"\xff")
    (project / "invalid.py").write_text("def broken(:\n")
    (project / "large.py").write_text("a\n" * 100_000)
    monkeypatch.setattr(feature_index, "_MAX_SOURCE", 100)
    data = feature_index.inventory(Context(project, PLUGIN), all_files=True)
    assert data["counts"]["binary"] == 2 and data["counts"]["lines"] == 100_002
    assert data["files"]["opaque"]["lines"] is None and data["files"]["other"]["range"] == []
    assert data["files"]["invalid.py"]["symbol_status"] == "syntax_error"
    assert data["files"]["large.py"]["symbol_status"] == "too_large"
    assert data["files"]["large.py"]["range"] == [1, 100_000]


def test_never_crosses_links_or_reads_unlisted_or_ignored_paths(project):
    outside = project.parent / "outside"
    outside.mkdir()
    secret = outside / "hidden.py"
    secret.write_text("def outside_data(): pass\n")
    (project / ".gitignore").write_text("ignored.py\n")
    (project / "ignored.py").write_text(secret.read_text())
    (project / "link.py").symlink_to(secret)
    ancestor = project / "sub"
    ancestor.mkdir()
    (ancestor / "hidden.py").touch()
    git(project, "add", "sub")
    (ancestor / "hidden.py").unlink()
    ancestor.rmdir()
    ancestor.symlink_to(outside, target_is_directory=True)
    ctx = Context(project, PLUGIN)
    children = feature_index.inventory(ctx, ["link.py", "sub/hidden.py", "ignored.py", ".git/config"])["files"]
    assert children["link.py"]["kind"] == "symlink"
    assert children["sub/hidden.py"]["kind"] == "unreadable"
    assert children["ignored.py"]["kind"] == children[".git/config"]["kind"] == "unlisted"
    assert all(row["lines"] is None for row in children.values())
    assert "outside_data" not in json.dumps(children)
    for invalid in ("../outside/hidden.py", str(secret), "sub/../README.md", "."):
        with pytest.raises(FactoryError) as caught:
            feature_index.inventory(ctx, [invalid])
        assert caught.value.code == "invalid_path"


def test_submodules_and_special_entries_are_opaque(project):
    git(project, "update-index", "--add", "--cacheinfo", f"160000,{git(project, 'rev-parse', 'HEAD')},vendor")
    path = project / "README.md"
    path.unlink()
    os.mkfifo(path)
    result = feature_index.inventory(Context(project, PLUGIN), all_files=True)
    assert result["files"]["vendor"]["kind"] == "submodule"
    assert result["files"]["README.md"]["kind"] == "special"
    assert result["counts"]["lines"] == 0


def test_nested_project_omits_neighbors_and_samples_only_limit_display(project):
    inside = project / "suite"
    inside.mkdir()
    for i in range(23):
        (inside / f"{i}.py").write_text("pass")
    git(project, "add", "suite/0.py")
    data = feature_index.inventory(Context(inside, PLUGIN), all_files=True)
    assert data["counts"]["files"] == len(data["files"]) == data["counts"]["unmapped_lines"] == 23
    assert len(data["gaps"]["unmapped"]) == data["sample_limit"] == 20
    assert "0.py" in data["files"] and "../README.md" not in data["files"]


def test_fails_closed_on_non_repository_and_linked_map(tmp_path, project):
    with pytest.raises(FactoryError) as caught:
        feature_index.inventory(Context(tmp_path, PLUGIN))
    assert caught.value.code == "git_failed"
    ctx = Context(project, PLUGIN)
    ctx.state.mkdir()
    features.map_path(ctx).symlink_to(tmp_path / "absent")
    with pytest.raises(FactoryError) as caught:
        feature_index.inventory(ctx)
    assert caught.value.code == "invalid_path"


def test_graph_keeps_direct_cycles_and_fan_in_without_counting_read_aliases_twice(project):
    ctx = Context(project, PLUGIN)
    assert feature_index.inventory(ctx, all_files=True)["graph"]["links"] == []
    checks = ["do-not-execute"]
    features.add(ctx, "a", {"title": "A", "writes": ["routes/item"], "reads": ["responses"],
                            "status": "verified", "tests": checks})
    features.add(ctx, "b", {"title": "B", "writes": ["routes/item"], "reads": ["routes/item"],
                            "status": "blocked", "tests": checks})
    features.add(ctx, "c", {"title": "C", "writes": ["responses"],
                            "reads": ["routes/item", "routes/*", "routes"], "status": "shipped"})
    features.add(ctx, "d", {"title": "D", "reads": ["routes/*", "external"],
                            "status": "regressed", "tests": checks})
    summary = feature_index.inventory(ctx, ["README.md"])["graph"]
    graph = feature_index.inventory(ctx, all_files=True)["graph"]
    links = graph.pop("links")
    assert graph == summary
    assert graph["declared_links"] == len(links) == 7
    assert graph["self_links"] == graph["both_runnable"] == 1
    assert graph["missing_tests"] == 3 and graph["nonrunnable_status"] == 4
    assert "do-not-execute" not in json.dumps(links)
    by_pair = {(link["writer"], link["reader"]): link for link in links}
    assert set(by_pair) == {("a", "b"), ("a", "c"), ("a", "d"), ("b", "b"), ("b", "c"), ("b", "d"), ("c", "a")}
    assert by_pair["b", "c"] == {
        "writer": "b", "reader": "c", "data": "routes/item", "reads": ["routes", "routes/*", "routes/item"],
        "missing_tests": ["c"], "nonrunnable_status": {"b": "blocked"},
    }
    assert by_pair["a", "d"]["missing_tests"] == [] and by_pair["a", "d"]["nonrunnable_status"] == {}


def test_graph_counts_distinct_data_between_the_same_features_and_broad_writers(project):
    ctx = Context(project, PLUGIN)
    features.add(ctx, "send", {"title": "Send", "writes": ["topic/*", "topic/other", "unread"]})
    features.add(ctx, "receive", {"title": "Receive", "reads": ["topic/one", "topic/other"]})
    graph = feature_index.inventory(ctx, all_files=True)["graph"]
    assert graph["declared_links"] == graph["missing_tests"] == graph["nonrunnable_status"] == 2
    assert graph["both_runnable"] == graph["self_links"] == 0
    assert [row["data"] for row in graph["links"]] == ["topic/*", "topic/other"]
    assert graph["links"][0]["reads"] == ["topic/one", "topic/other"]
