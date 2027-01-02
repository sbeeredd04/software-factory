"""Synchronization needs evidence of a move, independent of feature verification."""
import json

import pytest

from conftest import PLUGIN, git
from factory_cli import feature_select, feature_sync, features
from factory_cli.common import Context, FactoryError, state_home
from test_features import _verify_project, add


def fixture(root, files=("./old.py",), extra=None):
    (root / "old.py").write_text("print(1)\n")
    git(root, "add", ".")
    git(root, "commit", "-qm", "source")
    ctx = Context(root, root)
    features.add(ctx, "send", {"files": list(files), "title": "Send", "tests": ["false"], "status": "shipped",
                               "writes": ["receipt"], **(extra or {})})
    return ctx


@pytest.mark.parametrize("kind", ["working", "staged", "committed"])
def test_exact_move_dry_run_projection_and_single_atomic_apply(project, kind):
    ctx = fixture(project)
    base = git(project, "rev-parse", "HEAD")
    features.add(ctx, "review", {"title": "Review", "reads": ["receipt"], "tests": ["false"], "status": "verified"})
    doc = json.loads(features.map_path(ctx).read_text())
    doc["owner"] = "unknown to the kernel"
    doc["features"]["send"]["notes"] = {"intent": 123}
    features.map_path(ctx).write_text(json.dumps(doc))
    before = features.map_path(ctx).read_bytes()
    (project / "old.py").rename(project / "new name.py")
    if kind != "working":
        git(project, "add", "-u")
        git(project, "add", "new name.py")
    if kind == "committed":
        git(project, "commit", "-qm", "move")
    report = feature_sync.sync(ctx, base)
    assert report["moves"] == [{"from": "old.py", "to": "new name.py", "features": ["send"]}]
    assert not report["applied"] and not report["changed"] and not report["review"]
    current = features.load(ctx)
    projected, _ = feature_sync.projected(ctx, base, current, feature_select.changed_files(project, base))
    for path in ["new name.py", "old.py"]:
        assert feature_select.select(projected, [path])["selected"] == ["review", "send"]
    assert current["send"]["files"] == ["./old.py"]
    assert features.map_path(ctx).read_bytes() == before
    assert feature_sync.sync(ctx, base, apply=True)["changed"]
    after = json.loads(features.map_path(ctx).read_text())
    doc["features"]["send"]["files"] = ["new name.py"]
    doc["features"]["send"]["updated"] = after["features"]["send"]["updated"]
    assert doc == after
    assert not feature_sync.sync(ctx, base, apply=True)["changed"]


@pytest.mark.parametrize("case", ["edited", "copy", "duplicate_base", "changed_mode", "empty", "glob",
                                   "directory", "test_command", "data", "conflict", "symlink", "pattern_name"])
def test_unproven_moves_preserve_original_map(project, case):
    if case == "duplicate_base":
        (project / "other.py").write_text("print(1)\n")
    extra = {"test_command": {"tests": ["python old.py"]}, "data": {"reads": ["old.py"]}}
    patterns = {"glob": ["*.py"], "directory": ["old.py/"]}
    ctx = fixture(project, patterns.get(case, ["old.py"]), extra.get(case))
    if case == "empty":
        (project / "old.py").write_text("")
        git(project, "commit", "-qam", "empty")
    if case == "conflict":
        features.add(ctx, "owner", {"title": "Other", "files": ["new.py"]})
    dest = project / ("new[0].py" if case == "pattern_name" else "new.py")
    (project / "old.py").rename(dest)
    if case == "edited":
        dest.write_text("print(2)\n")
    if case == "copy":
        (project / "copy.py").write_bytes(dest.read_bytes())
    if case == "changed_mode":
        dest.chmod(0o755)
    if case == "symlink":
        out = project.parent / "outside"
        dest.rename(out)
        dest.symlink_to(out)
    before = features.map_path(ctx).read_bytes()
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert not report["moves"] and not report["changed"] and report["review"]
    assert features.map_path(ctx).read_bytes() == before


def test_recompute_after_preview_without_overwriting_a_manual_edit(project):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    assert feature_sync.sync(ctx, "HEAD")["moves"]
    features.update(ctx, "send", {"files": ["manual.py"]})
    assert not feature_sync.sync(ctx, "HEAD", apply=True)["changed"]
    assert features.load(ctx)["send"]["files"] == ["manual.py"]


def test_missing_added_and_modified_are_visible_even_without_a_move(project):
    ctx = fixture(project)
    (project / "old.py").unlink()
    (project / "README.md").write_text("modified")
    (project / "fresh.py").write_text("new")
    report = feature_sync.sync(ctx, "HEAD")
    assert {item["path"] for item in report["review"]} == {"old.py", "README.md", "fresh.py"}


def test_failed_write_is_atomic(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    old = features.map_path(ctx).read_bytes()
    monkeypatch.setenv("FACTORY_FAULT", "enospc:features.json")
    with pytest.raises(OSError):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert features.map_path(ctx).read_bytes() == old


def test_blocked_state_never_redirects_writes(project):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    outside = project.parent / "outside"
    ctx.state.rename(outside)
    ctx.state.symlink_to(outside)
    with pytest.raises(FactoryError):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert json.loads((outside / "features.json").read_text())["features"]["send"]["files"] == ["./old.py"]


def test_stale_declarations_and_unowned_additions_are_reviewable(project):
    ctx = fixture(project, ["stale.py", "old.py"])
    (project / "new.py").write_text("print(1)\n")
    (project / "old.py").write_text("print(2)\n")
    report = feature_sync.sync(ctx, "HEAD")
    assert not report["moves"]
    assert {r["path"]: r["reason"] for r in report["review"]} == {
        "stale.py": "missing", "new.py": "added", "old.py": "changed"
    }


def test_automatic_projection_skips_tree_scan_for_ordinary_edits(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").write_text("print(2)\n")
    monkeypatch.setattr(feature_sync.fair_base, "_git", lambda *args: pytest.fail("unnecessary Git query"))
    feats = features.load(ctx)
    projected, report = feature_sync.projected(ctx, "HEAD", feats, ["old.py"])
    assert projected == feats
    assert report["review"] == [{"path": "old.py", "reason": "changed"}]


def test_manual_edit_during_sync_is_preserved(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    path = features.map_path(ctx)
    original = feature_sync._moves

    def edit(*args):
        doc = json.loads(path.read_bytes())
        doc["custom"] = "saved during sync"
        path.write_text(json.dumps(doc))
        return original(*args)

    monkeypatch.setattr(feature_sync, "_moves", edit)
    with pytest.raises(FactoryError, match="changed during sync"):
        feature_sync.sync(ctx, "HEAD", apply=True)
    assert json.loads(path.read_bytes())["custom"] == "saved during sync"
    assert features.load(ctx)["send"]["files"] == ["./old.py"]


def test_lane_may_preview_but_not_replace_shared_mapping(project):
    ctx = fixture(project)
    lane = Context(project / "lane", ctx.plugin_root, home=project)
    lane.project.mkdir()
    assert not feature_sync.sync(lane, "HEAD")["applied"]
    with pytest.raises(FactoryError, match="checkout owning the map"):
        feature_sync.sync(lane, "HEAD", apply=True)


def test_only_git_deletions_can_prove_moves(project, monkeypatch):
    ctx = fixture(project)
    (project / "old.py").rename(project / "new.py")
    monkeypatch.setattr(feature_select, "changed_files", lambda *_: ["new.py"])
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert not report["moves"]
    assert {item["path"] for item in report["review"]} == {"old.py", "new.py"}
    assert features.load(ctx)["send"]["files"] == ["./old.py"]


def test_nested_sources_shared_across_features_move_together(project):
    ctx = fixture(project)
    features.add(ctx, "second", {"title": "Another", "files": ["old.py"]})
    (project / "src").mkdir()
    (project / "old.py").rename(project / "src/new.py")
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert report["moves"] == [{"from": "old.py", "to": "src/new.py", "features": ["second", "send"]}]
    assert all(entry["files"] == ["src/new.py"] for entry in features.load(ctx).values())


@pytest.mark.parametrize("alias", ["./src//./old.py", "lib/./new.py", ".//lib/"])
def test_sync_leaves_conflicting_file_spellings_for_review(project, cli, alias):
    (project / "src").mkdir()
    (project / "src/old.py").write_text("print(1)\n")
    git(project, "add", "src/old.py")
    git(project, "commit", "-qm", "source")
    add(cli, project, "send", "--file", "./src/old.py")
    add(cli, project, "other", "--file", alias, "--writes", "receipt")
    add(cli, project, "review", "--reads", "receipt", "--test", "true", "--status", "verified")
    before = cli(project, "feature", "show")[1]
    (project / "lib").mkdir()
    (project / "src/old.py").rename(project / "lib/new.py")

    code, affected, _ = cli(project, "feature", "affected", "--base", "HEAD")
    assert code == 0 and affected["selected"] == ["review"] and not affected.get("moves")
    code, report, _ = cli(project, "feature", "sync", "--base", "HEAD", "--apply")
    assert code == 0 and not report["moves"] and not report["changed"]
    assert {"path": "src/old.py", "reason": "conflict"} in report["review"]
    assert report["conflicts"] == [{"from": "src/old.py", "to": "lib/new.py", "features": ["other"]}]
    assert "conflicts" not in affected
    assert cli(project, "feature", "show")[1] == before


def test_sync_only_names_features_blocking_a_unique_move(project, cli):
    add(cli, project, "source", "--file", "README.md")
    add(cli, project, "legacy", "--test", "echo private README.md")
    add(cli, project, "data", "--reads", "README.md", "--writes", "guide.md")
    (project / "README.md").rename(project / "guide.md")
    (project / "other.md").write_text("unrelated")
    code, report, raw = cli(project, "feature", "sync", "--base", "HEAD")
    assert code == 0 and not report["moves"] and not report["applied"]
    assert report["conflicts"] == [{"from": "README.md", "to": "guide.md", "features": ["data", "legacy"]}]
    assert "private" not in raw

    (project / "other.md").write_bytes((project / "guide.md").read_bytes())
    code, report, _ = cli(project, "feature", "sync", "--base", "HEAD")
    assert code == 0 and "conflicts" not in report
    assert {"path": "README.md", "reason": "ambiguous"} in report["review"]


def test_unsafe_paths_and_linked_directories_never_become_owners(project):
    ctx = fixture(project)
    (project / "old.py").unlink()
    outside = project.parent / "outside"
    outside.mkdir()
    (outside / "candidate.py").write_text("print(1)\n")
    (project / "redirect").symlink_to(outside)
    paths = ["old.py", "../outside/candidate.py", "redirect/candidate.py", str(outside / "candidate.py")]
    _, report = feature_sync.projected(ctx, "HEAD", features.load(ctx), paths)
    assert not report["moves"]
    assert {item["path"] for item in report["review"]} == set(paths)


def test_cli_sync_and_affected_cover_both_paths_without_inventing_a_check(project, cli):
    ctx = fixture(project)
    base = git(project, "rev-parse", "HEAD")
    (project / "old.py").rename(project / "new.py")
    original = features.map_path(ctx).read_bytes()
    code, preview, _ = cli(project, "feature", "sync", "--base", base)
    assert code == 0 and not preview["applied"] and not preview["changed"]
    code, actual, _ = cli(project, "feature", "affected", "--base", base)
    assert code == 0 and actual["changed"] == ["new.py", "old.py"]
    assert actual["moves"] == preview["moves"] == [{"from": "old.py", "to": "new.py", "features": ["send"]}]
    assert actual["unmatched"] == [] and "_sync_map" not in actual
    assert actual["tests"] == feature_select.select(features.load(ctx), actual["changed"])["tests"]
    code, hypothetical, _ = cli(project, "feature", "affected", "--file", "new.py")
    assert code == 0 and hypothetical["unmatched"] == ["new.py"]
    assert features.map_path(ctx).read_bytes() == original
    code, applied, _ = cli(project, "feature", "sync", "--base", base, "--apply")
    assert code == 0 and applied["applied"] and applied["changed"]
    assert features.load(ctx)["send"]["files"] == ["new.py"]


@pytest.mark.parametrize("options", [[], ["--apply"]])
def test_cli_no_map_is_a_no_op(project, cli, options):
    code, result, _ = cli(project, "feature", "sync", "--base", "HEAD", *options)
    assert code == 0 and result["reason"] == "no_map"
    assert not result["moves"] and not result["changed"] and not result["review"]
    assert not (project / ".factory" / "features.json").exists()
    assert not (project / ".factory" / "cache" / "features.lock").exists()


def _prepared(project, *, committed=True):
    fixture(project, extra={"tests": ["test -s new.py"]})
    ctx = Context(project, PLUGIN)
    base = git(project, "rev-parse", "HEAD")
    (project / "old.py").rename(project / "new.py")
    (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    if committed:
        git(project, "add", "--", "old.py", "new.py")
        git(project, "commit", "-qm", "move")
    paths = feature_select.changed_files(project, base)
    selected = feature_select.select_change(ctx, base, features.load(ctx), paths)
    assert len(selected["moves"]) == 1
    return ctx, selected, base


@pytest.mark.parametrize("case,reason", [
    ("edited", "moves_changed"), ("relocated", "moves_changed"), ("declarations", "map_changed"),
    ("lane", "lane"), ("different_checks", "checks_changed"), ("off_at_start", "disabled"),
    ("off_at_end", "disabled"), ("string", "disabled"), ("fault", "sync_error")
])
def test_automatic_sync_can_only_apply_the_verified_selection(project, monkeypatch, case, reason):
    ctx, selected, base = _prepared(project)
    if case == "edited":
        (project / "new.py").write_text("changed\n")
    elif case == "relocated":
        (project / "new.py").rename(project / "not_verified.py")
    elif case == "declarations":
        features.update(ctx, "send", {"title": "Human edit"})
    elif case == "lane":
        ctx = Context(project / "lane", PLUGIN, home=project)
    elif case == "different_checks":
        selected["tests"] = []
    elif case == "off_at_end":
        (ctx.state / "overrides.toml").unlink()
    elif case == "string":
        (ctx.state / "overrides.toml").write_text('[features]\nsync_moves = "true"\n')
    elif case == "fault":
        monkeypatch.setenv("FACTORY_FAULT", "enospc:features.json")
    before = features.map_path(ctx).read_bytes()
    result = feature_sync.after_pass(ctx, base, selected, enabled=case != "off_at_start")
    assert result == {"applied": 0, "pending": 1, "why": reason}
    assert features.map_path(ctx).read_bytes() == before


def test_sync_can_keep_a_separate_owner_from_the_comparison_map(project):
    fixture(project)
    ctx = Context(project, PLUGIN)
    features.add(ctx, "guide", {"title": "Guide", "files": ["README.md"], "tests": ["true"], "status": "verified"})
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "track declarations")
    base = git(project, "rev-parse", "HEAD")
    features.update(ctx, "guide", {"files": ["notes.md"]})
    (project / "README.md").write_text("revised")
    (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-qam", "move and edit")
    paths = feature_select.changed_files(project, base)
    chosen = feature_select.select_change(ctx, base, features.load(ctx), paths)
    assert chosen["selected"] == ["guide", "send"]
    assert feature_sync.after_pass(ctx, base, chosen, enabled=True) == {"applied": 1, "pending": 0}
    current = features.load(ctx)
    assert current["send"]["files"] == ["new.py"]
    assert current["guide"]["files"] == ["notes.md"]


def test_automatic_sync_rejects_additional_exact_moves_since_projection(project):
    (project / "extra.py").write_text("print(123)\n")
    fixture(project, files=["old.py", "extra.py"])
    ctx = Context(project, PLUGIN)
    (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    (project / "old.py").rename(project / "new.py")
    paths = feature_select.changed_files(project, "HEAD")
    selected = feature_select.select_change(ctx, "HEAD", features.load(ctx), paths)
    (project / "extra.py").rename(project / "later.py")
    assert len(feature_sync.sync(ctx, "HEAD")["moves"]) == 2
    assert feature_sync.after_pass(ctx, "HEAD", selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "moves_changed"
    }
    assert features.load(ctx)["send"]["files"] == ["old.py", "extra.py"]


@pytest.mark.parametrize("enabled,passing,committed", [
    (True, True, True), (False, True, True), (True, False, True), (True, True, False)
])
def test_kernel_verify_auto_sync_requires_an_opt_in_and_a_pass(project, cli, enabled, passing, committed):
    ctx = Context(project, PLUGIN)
    if enabled:
        ctx.state.mkdir()
        (ctx.state / "overrides.toml").write_text("[features]\nsync_moves = true\n")
    _verify_project(cli, project, example=True)
    command = "test -s moved.md" if passing else "test ! -s moved.md"
    add(cli, project, "docs", "--status", "shipped", "--file", "README.md", "--test", command)
    (project / "README.md").rename(project / "moved.md")
    if committed:
        git(project, "add", "--", "README.md", "moved.md")
        git(project, "commit", "-qm", "move")
    code, data, _ = cli(project, "verify", "t2", "--session", "s")
    assert code == 0 and data["verdict"] == ("pass" if passing else "fail"), data
    summary = data["feature_checks"]
    assert summary["moves"] == 1
    if enabled and passing and committed:
        assert summary["sync"] == {"applied": 1, "pending": 0}
        assert features.load(ctx)["docs"]["files"] == ["moved.md"]
    else:
        assert features.load(ctx)["docs"]["files"] == ["README.md"]
        if passing:
            assert summary["sync"] == {"applied": 0, "pending": 1, "why": "uncommitted" if enabled else "disabled"}
        else:
            assert "sync" not in summary
    if passing:
        code, proof, _ = cli(project, "feature", "evidence", "t2")
        assert code == 0 and proof["state"] == "current" and proof["checks"] == {"docs": "pass"}


def test_automatic_sync_rechecks_opt_in_under_lock(project, monkeypatch):
    ctx, selected, base = _prepared(project)
    before = features.map_path(ctx).read_bytes()
    values = iter([True, False])
    monkeypatch.setattr(feature_sync, "_opted_in", lambda _: next(values))
    assert feature_sync.after_pass(ctx, base, {}, enabled=True) is None
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "disabled"
    }
    assert features.map_path(ctx).read_bytes() == before


@pytest.mark.parametrize("state", ["working", "staged", "committed_other_content"])
def test_uncommitted_moves_keep_the_old_owner_when_discarded(project, state):
    ctx, selected, base = _prepared(project, committed=False)
    if state == "staged":
        git(project, "add", "--", "old.py", "new.py")
    elif state == "committed_other_content":
        (project / "new.py").write_text("other\n")
        git(project, "add", "--", "old.py", "new.py")
        git(project, "commit", "-qm", "edited move")
        (project / "new.py").write_text("print(1)\n")
    assert selected["selected"] == ["send"] and not selected["unmatched"]
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "uncommitted"
    }
    (project / "new.py").rename(project / "old.py")
    (project / "old.py").write_text("print(2)\n")
    assert feature_select.select(features.load(ctx), ["old.py"])["selected"] == ["send"]


def test_linked_checkout_keeps_old_path_and_its_downstream_checks(project):
    ctx, _, base = _prepared(project)
    features.add(ctx, "review", {"title": "Review", "reads": ["receipt"], "tests": ["true"], "status": "verified"})
    lane = project.parent / "lane"
    git(project, "worktree", "add", "--detach", str(lane), base)
    selected = feature_select.select_change(ctx, base, features.load(ctx), feature_select.changed_files(project, base))
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {
        "applied": 0, "pending": 1, "why": "multiple_worktrees"
    }
    linked = Context(lane, PLUGIN, home=state_home(lane))
    assert linked.lane and linked.state == ctx.state
    (lane / "old.py").write_text("print(2)\n")
    result = feature_select.affected_command(linked, base, None)
    assert result["changed"] == ["old.py"]
    assert result["selected"] == ["review", "send"]


@pytest.mark.parametrize("automatic", [False, True])
@pytest.mark.parametrize("change", ["edit", "restore", "copy", "symlink"])
def test_candidate_changes_during_sync_keep_the_original_map(project, monkeypatch, automatic, change):
    ctx, selected, base = _prepared(project)
    before = features.map_path(ctx).read_bytes()
    original = feature_sync._moves

    def change_after_inspection(*args):
        moves = original(*args)
        if moves:
            dest = project / "new.py"
            if change == "edit":
                dest.write_text("print(2)\n")
            elif change == "restore":
                dest.rename(project / "old.py")
            elif change == "copy":
                (project / "copy.py").write_bytes(dest.read_bytes())
            else:
                dest.unlink()
                dest.symlink_to("README.md")
        return moves

    monkeypatch.setattr(feature_sync, "_moves", change_after_inspection)
    if automatic:
        assert feature_sync.after_pass(ctx, base, selected, enabled=True)["why"] == "moves_changed"
    else:
        with pytest.raises(FactoryError, match="File moves changed"):
            feature_sync.sync(ctx, base, apply=True)
    assert features.map_path(ctx).read_bytes() == before


def test_nested_project_committed_move_uses_project_relative_paths(project):
    child = project / "service"
    child.mkdir()
    ctx, selected, base = _prepared(child)
    assert feature_sync.after_pass(ctx, base, selected, enabled=True) == {"applied": 1, "pending": 0}
    assert features.load(ctx)["send"]["files"] == ["new.py"]


def test_sync_checks_each_declaration_once_for_several_moves(project, cli, monkeypatch):
    from unittest.mock import Mock

    for name in ("first", "second"):
        (project / name).write_text(name)
    git(project, "add", "first", "second")
    git(project, "commit", "-qm", "two files")
    add(cli, project, "owner", "--file", "first", "--file", "second")
    add(cli, project, "reader", "--file", "new/s*", "--reads", "second", "--test", "check second")
    (project / "new").mkdir()
    for name in ("first", "second"):
        (project / name).rename(project / "new" / name)
    spellings = Mock(wraps=feature_select._file_spellings)
    monkeypatch.setattr(feature_select, "_file_spellings", spellings)
    report = feature_sync.sync(Context(project, PLUGIN), "HEAD")
    assert report["moves"] == [{"from": "first", "to": "new/first", "features": ["owner"]}]
    assert report["conflicts"] == [{"from": "second", "to": "new/second", "features": ["reader"]}]
    assert spellings.call_count == 3


@pytest.mark.parametrize("case", ["edited", "copy", "duplicate_base", "changed_mode", "late_owner",
                                  "reassigned", "conflict", "symlink", "empty", "no_parent_map"])
def test_later_edits_do_not_infer_unproven_ownership(project, case):
    ctx = fixture(project, files=["other.py"] if case == "late_owner" else ["old.py"])
    old, new = project / "old.py", project / "new.py"
    if case == "empty":
        old.write_text("")
    if case == "duplicate_base":
        (project / "other.py").write_bytes(old.read_bytes())
    if case != "no_parent_map":
        git(project, "add", "-f", ".factory/features.json")
    git(project, "add", "--", "old.py")
    if case == "duplicate_base":
        git(project, "add", "other.py")
    git(project, "commit", "--allow-empty", "-qm", "before move")
    old.rename(new)
    if case == "edited":
        new.write_text("print(3)\n")
    if case == "copy":
        (project / "copy.py").write_bytes(new.read_bytes())
    if case == "changed_mode":
        new.chmod(0o755)
    if case == "symlink":
        new.unlink()
        new.symlink_to("README.md")
    if case == "late_owner":
        features.update(ctx, "send", {"files": ["old.py"]})
    git(project, "add", "-A")
    git(project, "commit", "-qm", "move")
    if case == "reassigned":
        features.update(ctx, "send", {"files": ["other.py"]})
    if case == "conflict":
        features.add(ctx, "other", {"title": "Other", "reads": ["old.py"]})
    if case == "symlink":
        new.unlink()
    new.write_text("print(2)\n")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["unmatched"] == ["new.py"]
    assert not result["selected"] and not result["reasons"] and "moves" not in result


def test_mapped_edit_does_not_search_parents(project, monkeypatch):
    ctx = fixture(project)
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "declare source")
    (project / "old.py").write_text("print(2)\n")
    monkeypatch.setattr(feature_sync, "base_moves", lambda *args: pytest.fail("unnecessary history search"))
    assert feature_select.affected_command(ctx, "HEAD", None)["selected"] == ["send"]


@pytest.mark.parametrize("follow", ["docs", "modified", "copy", "reuse", "replaced", "folder"])
def test_unrelated_commit_does_not_forget_a_moved_reader(project, follow):
    ctx = fixture(project)
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "declare before move")
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-qm", "move the source")
    dest = project / "new.py"
    if follow == "replaced":
        git(project, "rm", "new.py")
        git(project, "commit", "-qm", "retire the destination")
        dest.write_text("print(1)\n")
    if follow == "folder":
        (project / "old.py").mkdir()
        (project / "guide.md").write_text("Notes")
    if follow == "docs":
        (project / "guide.md").write_text("Dispatch notes")
    if follow == "modified":
        dest.write_text("print(99)\n")
    if follow == "copy":
        (project / "copy.py").write_bytes(dest.read_bytes())
    if follow == "reuse":
        (project / "old.py").write_text("print(9)\n")
    git(project, "add", ".")
    git(project, "commit", "-qm", "intervening work")
    dest.write_text("print(2)\n")
    if follow == "docs":
        (project / "guide.md").write_text("More notes")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["selected"] == (["send"] if follow in ("docs", "folder") else [])
    assert "new.py" in result["unmatched"] and "moves" not in result


def test_grouped_history_keeps_earlier_moves_and_rejects_replacements(project, monkeypatch):
    from unittest.mock import Mock

    ctx = Context(project, PLUGIN)
    names = ("one", "two", "three", "four")
    for name in names:
        (project / name).write_text(name)
        features.add(ctx, name, {"title": name, "files": [name], "tests": ["true"], "status": "shipped"})
    git(project, "add", "-f", ".factory/features.json", *names)
    git(project, "commit", "-qm", "declare sources")
    for group in (names[:3], names[3:]):
        for name in group:
            (project / name).rename(project / f"new {name}")
        git(project, "add", "-A")
        git(project, "commit", "-qm", "move sources")
    git(project, "rm", "new three")
    git(project, "commit", "-qm", "retire one destination")
    (project / "new three").write_text("three")
    git(project, "add", "new three")
    git(project, "commit", "-qm", "reuse its name and bytes")
    for name in names:
        (project / f"new {name}").write_text("edit")
    history = Mock(wraps=feature_sync.fair_base._git)
    monkeypatch.setattr(feature_sync.fair_base, "_git", history)
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["selected"] == ["four", "one", "two"]
    assert sorted(result["unmatched"]) == sorted(f"new {name}" for name in names)
    assert len([call for call in history.call_args_list if "log" in call.args]) == 5


def test_initial_comparison_does_not_scan_unavailable_history(project, monkeypatch):
    from unittest.mock import Mock

    ctx = Context(project, PLUGIN)
    for name in ("one", "two"):
        features.add(ctx, name, {"title": name, "files": [name], "tests": ["false"], "status": "shipped"})
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "--amend", "-qm", "first available snapshot")
    (project / "README.md").write_text("later edit")
    git(project, "commit", "-qam", "later change")
    history = Mock(wraps=feature_sync.fair_base._git)
    monkeypatch.setattr(feature_sync.fair_base, "_git", history)
    result = feature_select.affected_command(ctx, "HEAD^", None)
    assert result["unmatched"] == ["README.md"] and not result["selected"]
    assert not any("log" in call.args for call in history.call_args_list)


@pytest.mark.parametrize("failure", ["malformed", "git", "os"])
def test_unreadable_parent_report_keeps_existing_move_checks(project, monkeypatch, failure):
    ctx = fixture(project)
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "record owner")
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-qm", "move")
    (project / "new.py").write_text("print(2)")
    original = feature_sync.fair_base._git

    def unreadable(root, *args, **kwargs):
        if "rev-list" in args:
            if failure == "git":
                raise FactoryError("git_failed", "parent lookup unavailable")
            if failure == "os":
                raise OSError("process unavailable")
            return "unknown\n"
        return original(root, *args, **kwargs)

    monkeypatch.setattr(feature_sync.fair_base, "_git", unreadable)
    assert feature_select.affected_command(ctx, "HEAD", None)["selected"] == ["send"]


@pytest.mark.parametrize("commit", [False, True])
def test_sync_groups_only_new_exact_copies_for_review(project, commit):
    ctx = fixture(project)
    features.add(ctx, "print", {"title": "Print", "files": ["old.py"]})
    features.add(ctx, "receipt", {"title": "Receipt", "reads": ["receipt"], "tests": ["true"]})
    before = features.map_path(ctx).read_bytes()
    base = git(project, "rev-parse", "HEAD")
    (project / "old.py").rename(project / "live.py")
    for path in ("cold copy.py", "other mode.py"):
        (project / path).write_bytes((project / "live.py").read_bytes())
    (project / "other mode.py").chmod(0o755)
    (project / "unrelated.py").write_text("print(2)\n")
    if commit:
        git(project, "add", "-A")
        git(project, "commit", "-qm", "split")
    expected = [{"from": "old.py", "candidates": ["cold copy.py", "live.py"], "features": ["print", "send"]}]
    for apply in (False, True):
        report = feature_sync.sync(ctx, base, apply=apply)
        assert report["splits"] == expected
        assert not report["moves"] and not report["changed"]
        assert {"path": "old.py", "reason": "ambiguous"} in report["review"]
        assert features.map_path(ctx).read_bytes() == before
    current = features.load(ctx)
    projected, result = feature_sync.projected(ctx, base, current, feature_select.changed_files(project, base))
    assert "splits" not in result and projected == current


def test_multiple_originals_are_not_a_known_split(project):
    (project / "another.py").write_text("print(1)\n")
    ctx = fixture(project)
    (project / "old.py").rename(project / "one.py")
    (project / "two.py").write_bytes((project / "one.py").read_bytes())
    report = feature_sync.sync(ctx, "HEAD", apply=True)
    assert "splits" not in report and not report["moves"] and not report["changed"]


@pytest.mark.parametrize("interruption", ["none", "retired", "on_move", "reassigned", "unreadable"])
def test_check_the_owner_across_each_map_revision(project, interruption):
    ctx = fixture(project)
    features.add(ctx, "other", {"title": "Other", "files": ["other.py"]})
    path = features.map_path(ctx)

    def record():
        git(project, "add", "-f", ".factory/features.json")
        git(project, "commit", "-qm", "update the catalog")

    record()
    original = path.read_bytes()
    git(project, "mv", "old.py", "new.py")
    if interruption == "on_move":
        features.update(ctx, "send", {"files": ["other.py"]})
    record()
    if interruption == "retired":
        features.update(ctx, "send", {"files": ["other.py"]})
    elif interruption == "reassigned":
        features.update(ctx, "other", {"files": ["new.py"]})
    elif interruption == "unreadable":
        path.write_bytes(b"{")
    else:
        features.update(ctx, "other", {"files": ["elsewhere.py"]})
    record()
    path.write_bytes(original)
    record()
    (project / "new.py").write_text("print(2)\n")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["selected"] == (["send"] if interruption == "none" else [])
    assert result["unmatched"] == ["new.py"] and path.read_bytes() == original


def test_retired_command_does_not_hide_the_current_reader(project):
    ctx = fixture(project, extra={"tests": ["check old.py"]})
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "original check")
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-qm", "move")
    features.update(ctx, "send", {"tests": ["check new.py"]})
    (project / "new.py").write_text("print(2)\n")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["tests"] == [{"feature": "send", "command": "check new.py"}]


def test_lost_destination_owner_at_comparison_is_not_a_move(project):
    ctx = fixture(project)
    features.add(ctx, "next", {"title": "Next", "files": ["other.py"], "status": "verified", "tests": ["true"]})
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "declare owners")
    git(project, "mv", "old.py", "new.py")
    git(project, "commit", "-qm", "move")
    features.update(ctx, "next", {"files": ["new.py"]})
    git(project, "commit", "-qam", "assign destination")
    features.update(ctx, "next", {"files": ["other.py"]})
    (project / "new.py").write_text("print(2)\n")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["selected"] == ["next"]
    assert result["reasons"]["next"]["kind"] == "base_file"


def test_reader_retargeted_at_move_uses_only_its_current_command(project):
    ctx = fixture(project)
    features.add(ctx, "display", {"title": "Display", "reads": ["receipt"], "status": "verified",
                                 "tests": ["read old.py"]})
    git(project, "add", "-f", ".factory/features.json")
    git(project, "commit", "-qm", "reader with the old argument")
    git(project, "mv", "old.py", "new.py")
    features.update(ctx, "display", {"tests": ["read new.py"]})
    git(project, "commit", "-qam", "move and adjust the check")
    (project / "new.py").write_text("print(2)\n")
    result = feature_select.affected_command(ctx, "HEAD", None)
    assert result["selected"] == ["display", "send"]
    assert result["tests"][0] == {"feature": "display", "command": "read new.py"}
