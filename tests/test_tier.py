"""Tests for `factory tier` (ARCHITECTURE.md AD-10): computed from git, stored tier never lowers."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from conftest import git
from factory_cli import tier

T = "T-1"


def start(cli, project: Path) -> str:
    base = git(project, "rev-parse", "HEAD")
    code, data, _ = cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", base)
    assert code == 0, data
    return base


def write_lines(path: Path, count: int) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(f"line {n}\n" for n in range(count)))


def stored(project: Path) -> dict:
    return json.loads((project / ".factory" / "runs" / f"{T}.json").read_text())


def commit_file(project: Path, name: str, count: int) -> None:
    write_lines(project / name, count)
    git(project, "add", name)
    git(project, "commit", "-q", "-m", f"add {name}")


def test_small_change_is_low(cli, project: Path) -> None:
    start(cli, project)
    (project / "README.md").write_text("test\nmore\n")
    code, data, _ = cli(project, "tier", T)
    assert code == 0, data
    assert (data["tier"], data["computed"]) == ("low", "low")


def test_run_record_itself_is_not_counted(cli, project: Path) -> None:
    start(cli, project)
    _, data, _ = cli(project, "tier", T)
    assert data["reasons"] == ["0 lines changed in 0 files, at most tier.medium_lines 150"]


@pytest.mark.parametrize(("lines", "expected"), [(150, "low"), (151, "medium"), (600, "medium"), (601, "high")])
def test_size_thresholds(cli, project: Path, lines: int, expected: str) -> None:
    start(cli, project)
    commit_file(project, "src/big.py", lines)  # committed after base still counts
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == expected


def test_modified_and_deleted_lines_both_count(cli, project: Path) -> None:
    commit_file(project, "src/a.py", 100)
    start(cli, project)
    write_lines(project / "src/a.py", 0)  # 100 deleted
    write_lines(project / "src/b.py", 60)  # 60 added, untracked
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "medium"


@pytest.mark.parametrize("name", [".github/workflows/ci.yml", "db/migrations/001.sql",
                                  "migrations/002.sql", ".factory/overrides.toml"])
def test_protected_path_is_high(cli, project: Path, name: str) -> None:
    start(cli, project)
    (project / name).parent.mkdir(parents=True, exist_ok=True)
    (project / name).write_text("# one comment line\n")  # valid TOML, YAML and SQL
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "high" and any(name in r for r in data["reasons"])


def test_untracked_files_counted(cli, project: Path) -> None:
    start(cli, project)
    write_lines(project / "new" / "module.py", 200)
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "medium"


def test_untracked_bytecode_is_not_counted(cli, project: Path) -> None:
    start(cli, project)
    write_lines(project / "app.py", 10)
    (project / "__pycache__").mkdir()
    (project / "__pycache__" / "app.cpython-311.pyc").write_bytes(b"\0" * 4000)
    (project / "lib.pyc").write_bytes(b"\0" * 10)
    code, result, _ = cli(project, "tier", T)
    assert code == 0, result
    assert (result["tier"], result["reasons"][0]) == ("low", "10 lines changed in 1 files, at most tier.medium_lines 150"), result


def test_ignored_files_not_counted(cli, project: Path) -> None:
    (project / ".gitignore").write_text("build/\n")
    git(project, "add", ".gitignore")
    git(project, "commit", "-q", "-m", "ignore")
    start(cli, project)
    write_lines(project / "build" / "out.txt", 5000)
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "low"


def test_binary_file_counts_as_medium(cli, project: Path) -> None:
    start(cli, project)
    (project / "logo.png").write_bytes(b"\x89PNG\0\0\0binary")
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "medium"


def test_stored_high_never_lowered(cli, project: Path) -> None:
    start(cli, project)
    write_lines(project / ".github/workflows/ci.yml", 1)
    cli(project, "tier", T)
    (project / ".github/workflows/ci.yml").unlink()
    code, data, _ = cli(project, "tier", T)
    assert code == 0, data
    assert (data["tier"], data["computed"], stored(project)["tier"]) == ("high", "low", "high")


def test_tier_event_logged(cli, project: Path) -> None:
    start(cli, project)
    cli(project, "tier", T)
    assert stored(project)["history"][-1]["event"] == "tier"


def write_overrides(project: Path, text: str) -> None:
    path = project / ".factory" / "overrides.toml"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text)


def test_committed_overrides_change_thresholds(cli, project: Path) -> None:
    write_overrides(project, "[tier]\nmedium_lines = 1\n")
    git(project, "add", ".factory/overrides.toml")
    git(project, "commit", "-q", "-m", "overrides")
    start(cli, project)
    write_lines(project / "src/x.py", 5)
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "medium"


def test_change_cannot_lower_tier_through_overrides(cli, project: Path) -> None:
    start(cli, project)
    write_overrides(project, "[tier]\nprotected_paths = []\nmedium_lines = 99999\nhigh_lines = 99999\n")
    write_lines(project / ".github/workflows/ci.yml", 1)
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "high"


@pytest.mark.parametrize("name", ["runs/notes/hidden.py", "runs/hidden.py", "queue/hidden.py", "hidden.py"])
def test_files_beside_run_records_still_counted(cli, project: Path, name: str) -> None:
    start(cli, project)
    write_lines(project / ".factory" / name, 200)
    _, data, _ = cli(project, "tier", T)
    assert data["computed"] == "medium"


@pytest.mark.parametrize("folder", [".factory/tickets/T-1", ".factory/intent"])
def test_ticket_and_intent_files_not_counted(cli, project: Path, folder: str) -> None:
    start(cli, project)
    write_lines(project / folder / "notes.md", 2000)
    _, data, _ = cli(project, "tier", T)
    assert (data["computed"], data["reasons"][-1]) == ("low", "0 lines changed in 0 files, at most tier.medium_lines 150")


def test_option_like_base_sha_refused(cli, project: Path) -> None:
    cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha=--output=x")
    code, data, _ = cli(project, "tier", T)
    assert code == 1 and data["error"]["code"] == "invalid_base"


def test_missing_run_refused(cli, project: Path) -> None:
    code, data, _ = cli(project, "tier", T)
    assert code == 1 and data["error"]["code"] == "not_found"


def test_bad_base_sha_refused(cli, project: Path) -> None:
    cli(project, "run", "create", T, "--branch", "feat/x", "--base-sha", "deadbeef")
    code, data, _ = cli(project, "tier", T)
    assert code == 1 and data["error"]["code"] == "git_failed"


def test_invalid_ticket_refused(cli, project: Path) -> None:
    code, data, _ = cli(project, "tier", "../x")
    assert code == 1 and data["error"]["code"] == "invalid_ticket"


@pytest.mark.parametrize(("path", "pattern", "hit"), [
    (".github/workflows/a/b.yml", ".github/workflows/**", True),
    (".github/other.yml", ".github/workflows/**", False),
    ("a/b/migrations/x.sql", "**/migrations/**", True),
    ("migrationsx/y.sql", "**/migrations/**", False),
    ("src/a.py", "src/*.py", True),
    ("src/sub/a.py", "src/*.py", False),
])
def test_glob_matching(path: str, pattern: str, hit: bool) -> None:
    assert (tier.protected_match(path, [pattern]) is not None) is hit
