"""The lines a change adds (principle_checks.added_lines). A blocking principle check and the question whether a
change can hold a limit both rest on them, so they must be right whatever a file is called or git is told to print."""

from __future__ import annotations

import subprocess
from pathlib import Path

import pytest

from conftest import git
from factory_cli import principle_checks

ODD = ["my module.py", "caf\N{LATIN SMALL LETTER E WITH ACUTE}.py", 'we"ird.py', "back\\slash.py", "tab\there.py", " lead.py"]
OLD = "".join(f"old {n}\n" for n in range(1, 13))


def write(project: Path, files: dict[str, str | bytes]) -> None:
    for name, text in files.items():
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_bytes(text if isinstance(text, bytes) else text.encode())


def committed(project: Path, files: dict[str, str | bytes]) -> str:
    write(project, files)
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "base")
    return git(project, "rev-parse", "HEAD")


@pytest.mark.parametrize("name", ODD)
def test_an_odd_name_is_given_as_it_is(project: Path, name: str):
    base = committed(project, {name: "a = 1\n"})
    write(project, {name: "a = 1\nb = 2\n"})
    assert principle_checks.added_lines(project, base) == [(name, 2, "b = 2")]


@pytest.mark.parametrize("setting", [("diff.noprefix", "true"), ("diff.mnemonicPrefix", "true"), ("color.diff", "always"),
                                     ("diff.renames", "copies"), ("diff.interHunkContext", "9"), ("core.quotePath", "false")])
def test_the_users_git_settings_change_nothing(project: Path, setting: tuple[str, str]):
    base = committed(project, {"a b.py": OLD})
    git(project, "config", *setting)
    lines = OLD.splitlines()
    write(project, {"a b.py": "\n".join([*lines[:3], "new 4", *lines[4:8], "new 9", *lines[9:], "new 13"]) + "\n"})
    assert principle_checks.added_lines(project, base) == [("a b.py", 4, "new 4"), ("a b.py", 9, "new 9"), ("a b.py", 13, "new 13")]


def test_context_asked_for_in_the_environment_is_not_counted_as_added(project: Path, monkeypatch: pytest.MonkeyPatch):
    base = committed(project, {"a.py": OLD})
    monkeypatch.setenv("GIT_DIFF_OPTS", "-u3")
    write(project, {"a.py": OLD.replace("old 6\n", "new 6\nnew 7\n")})
    assert principle_checks.added_lines(project, base) == [("a.py", 6, "new 6"), ("a.py", 7, "new 7")]


def test_a_line_that_looks_like_a_diff_header_is_content(project: Path):
    base = committed(project, {"a.py": "x\n"})
    write(project, {"a.py": "x\n++ b/other.py\n@@ -1 +9 @@\ny = 2\n"})
    assert principle_checks.added_lines(project, base) == [
        ("a.py", 2, "++ b/other.py"), ("a.py", 3, "@@ -1 +9 @@"), ("a.py", 4, "y = 2")]


def test_a_removed_line_that_looks_like_a_header_is_not_one(project: Path):
    base = committed(project, {"a.sql": "-- a/x.py\nkeep\n"})
    write(project, {"a.sql": "keep\nadded\n"})
    assert principle_checks.added_lines(project, base) == [("a.sql", 2, "added")]


def test_only_a_newline_ends_a_line(project: Path):
    base = committed(project, {"a.py": "x\r\n"})
    write(project, {"a.py": "x\r\ny = '\x0c \N{LINE SEPARATOR}'\r\n", "new.py": "p\x0cq\r\nr\n"})
    assert principle_checks.added_lines(project, base) == [
        ("a.py", 2, "y = '\x0c \N{LINE SEPARATOR}'"), ("new.py", 1, "p\x0cq"), ("new.py", 2, "r")]


def test_a_file_that_is_not_utf8_still_counts_and_a_binary_one_does_not(project: Path):
    base = committed(project, {"a.py": "x\n"})
    write(project, {"a.py": b"x\nn = 'caf\xe9'\n", "new.py": b"m = '\xe9'\n", "new.bin": b"\x00\x01\n\x02\n"})
    assert [entry[:2] for entry in principle_checks.added_lines(project, base)] == [("a.py", 2), ("new.py", 1)]


def test_a_text_file_git_is_told_not_to_show_is_read_all_the_same(project: Path):
    base = committed(project, {".gitattributes": "gen/* -diff\n", "gen/a b.py": "x\n", "gen/logo.bin": b"\x00\x01\n"})
    write(project, {"gen/a b.py": "x\neval('2')\n", "gen/new.py": "eval('3')\n", "gen/logo.bin": b"\x00\x01\neval('4')\n"})
    git(project, "add", "-A")
    assert principle_checks.added_lines(project, base) == [("gen/a b.py", 2, "eval('2')"), ("gen/new.py", 1, "eval('3')")]
    assert principle_checks.grep(project, base, {"grep": r"eval\("}) == ["gen/a b.py:2", "gen/new.py:1"]


@pytest.mark.parametrize(("name", "text"), [("release notes.md", "y\n"), ("Makefile", "\tpytest\n")], ids=["in a name", "in a line"])
def test_a_change_that_holds_one_tab_is_read_to_its_end(project: Path, name: str, text: str):
    """Git ends a name that holds a space with a tab. The one tab was taken for a renamed file, whose names never came."""
    base = committed(project, {"a.py": "x\n"})
    write(project, {name: text})
    git(project, "add", "-A")
    assert principle_checks.added_lines(project, base) == [(name, 1, text.rstrip("\n"))]


def test_many_files_git_is_told_not_to_show_do_not_break_the_command_line(project: Path, monkeypatch: pytest.MonkeyPatch):
    base = committed(project, {".gitattributes": "gen/* -diff\n"})
    write(project, {f"gen/{n:03d}.py": f"x{n}\n" for n in range(25)})
    git(project, "add", "-A")
    monkeypatch.setattr(principle_checks, "NAMES", 10)
    assert len(principle_checks.added_lines(project, base)) == 25


def test_a_file_with_no_newline_at_the_end(project: Path):
    base = committed(project, {"a.py": "x"})
    write(project, {"a.py": "x\ny", "new.py": "z"})
    assert principle_checks.added_lines(project, base) == [("a.py", 1, "x"), ("a.py", 2, "y"), ("new.py", 1, "z")]


def test_a_converter_the_project_names_is_not_run(project: Path):
    base = committed(project, {".gitattributes": "*.py diff=broken\n", "a.py": "x\n"})
    git(project, "config", "diff.broken.textconv", "false")
    write(project, {"a.py": "x\ny\n"})
    assert subprocess.run(["git", "diff", base], cwd=project, capture_output=True).returncode != 0
    assert principle_checks.added_lines(project, base) == [("a.py", 2, "y")]


def test_a_renamed_file_counts_whole_unless_renames_are_followed(project: Path):
    base = committed(project, {"a.py": OLD})
    git(project, "mv", "a.py", "b.py")
    write(project, {"b.py": OLD + "new 13\n"})
    assert len(principle_checks.added_lines(project, base)) == 13
    assert principle_checks.added_lines(project, base, renames=True) == [("b.py", 13, "new 13")]


def test_a_project_in_a_folder_of_the_repository_is_read_by_its_own_names(project: Path):
    """Its .factory/ is no part of the change, and a scope such as src/*.py counts from the project."""
    base = committed(project, {".gitattributes": "*.sql -diff\n", "app/src/a.py": "x\n", "app/src/b.sql": "x\n"})
    write(project, {"app/src/a.py": "x\nprint(1)\n", "app/src/b.sql": "x\nprint(2)\n", "app/.factory/intent/log.jsonl": "print(3)\n"})
    git(project, "add", "-A")
    assert principle_checks.added_lines(project / "app", base) == [("src/a.py", 2, "print(1)"), ("src/b.sql", 2, "print(2)")]
    assert principle_checks.grep(project / "app", base, {"grep": r"\bprint\(", "scope": ["src/*.py"]}) == ["src/a.py:2"]


def test_a_blocking_check_sees_a_match_whatever_the_name_or_the_settings(project: Path):
    base = committed(project, {"my module.py": "x\n"})
    git(project, "config", "diff.noprefix", "true")
    write(project, {"my module.py": "x\nprint(1)\n"})
    assert principle_checks.grep(project, base, {"grep": r"\bprint\(", "scope": ["*.py"]}) == ["my module.py:2"]
