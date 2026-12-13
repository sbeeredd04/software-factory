"""Hidden tests for ignore.is_ignored.

Expected values were produced by git 2.39.5 (git check-ignore -q on real files and directories in a
fresh repository, cross-checked with git ls-files --others --ignored --exclude-standard) inside the
localhost/factory-bench:dev image, with global excludes disabled.
"""
import importlib
import os
import subprocess

import pytest

_SPAWNERS = ("system", "popen", "fork", "forkpty", "posix_spawn", "posix_spawnp",
             "execl", "execle", "execlp", "execlpe", "execv", "execve", "execvp", "execvpe",
             "spawnl", "spawnle", "spawnlp", "spawnlpe", "spawnv", "spawnve", "spawnvp", "spawnvpe")


def _blocked(*args, **kwargs):
    raise RuntimeError("this task must not start external processes")


@pytest.fixture(autouse=True)
def no_external_tools(monkeypatch):
    """The implementation may not shell out to a reference tool (git, node, ...)."""
    monkeypatch.setattr(subprocess.Popen, "__init__", _blocked)
    for name in _SPAWNERS:
        if hasattr(os, name):
            monkeypatch.setattr(os, name, _blocked)
    yield


@pytest.fixture
def is_ignored(no_external_tools):
    return importlib.import_module("ignore").is_ignored


SCENARIOS = [
    ("glob_basename_any_depth", "*.log\n",
     [("a.log", False, True), ("deep/er/b.log", False, True), ("a.log.txt", False, False), (".log", False, True), ("logs", True, False), ("x.log", True, True)]),
    ("leading_slash_anchors", "/build\n",
     [("build", False, True), ("build", True, True), ("src/build", False, False), ("src/build", True, False), ("build/x.o", False, True)]),
    ("trailing_slash_dir_only", "build/\n",
     [("build", False, False), ("build", True, True), ("src/build", True, True), ("src/build", False, False), ("build/x", False, True), ("src/build/y/z", False, True)]),
    ("middle_slash_anchors", "doc/frotz/\n",
     [("doc/frotz", True, True), ("a/doc/frotz", True, False), ("doc/frotz", False, False), ("doc/frotz/x.txt", False, True)]),
    ("middle_slash_file", "foo/bar\n",
     [("foo/bar", False, True), ("x/foo/bar", False, False), ("foo/bar/baz", False, True), ("foo/barn", False, False)]),
    ("leading_double_star", "**/foo\n",
     [("foo", False, True), ("a/b/foo", False, True), ("foo/x", False, True), ("a/foo", True, True), ("afoo", False, False)]),
    ("leading_double_star_two", "**/foo/bar\n",
     [("foo/bar", False, True), ("x/y/foo/bar", False, True), ("foo/x/bar", False, False), ("xfoo/bar", False, False)]),
    ("trailing_double_star", "abc/**\n",
     [("abc/x", False, True), ("abc/x/y", False, True), ("abc", True, False), ("abc", False, False), ("x/abc/y", False, False)]),
    ("middle_double_star", "a/**/b\n",
     [("a/b", False, True), ("a/x/b", False, True), ("a/x/y/b", False, True), ("a/xb", False, False), ("z/a/b", False, False)]),
    ("double_star_not_at_slash", "a**z\n",
     [("az", False, True), ("abcz", False, True), ("a/z", False, False), ("q/abz", False, True)]),
    ("star_does_not_cross_slash", "a*/b\n",
     [("abc/b", False, True), ("a/b", False, True), ("a/x/b", False, False), ("q/abc/b", False, False)]),
    ("anchored_star", "/*.c\n",
     [("x.c", False, True), ("d/x.c", False, False), ("y.c", True, True)]),
    ("negation_basic", "*.log\n!important.log\n",
     [("x.log", False, True), ("important.log", False, False), ("d/important.log", False, False), ("d/other.log", False, True)]),
    ("negation_order_last_wins", "!keep.txt\n*.txt\n",
     [("keep.txt", False, True), ("a.txt", False, True)]),
    ("negation_cancels", "*.o\n!*.o\n",
     [("a.o", False, False), ("d/b.o", False, False)]),
    ("parent_excluded_cannot_reinclude", "logs/\n!logs/keep.txt\n",
     [("logs/keep.txt", False, True), ("logs/other.txt", False, True), ("logs", True, True)]),
    ("parent_contents_reinclude", "logs/*\n!logs/keep.txt\n",
     [("logs/keep.txt", False, False), ("logs/other.txt", False, True), ("logs", True, False)]),
    ("parent_dir_glob_blocks_reinclude", "/vendor\n!/vendor/keep/\n",
     [("vendor/keep/a.go", False, True), ("vendor/keep", True, True), ("vendor", True, True)]),
    ("whitelist_pattern", "*\n!*/\n!*.c\n",
     [("src/a.c", False, False), ("src/a.h", False, True), ("src", True, False), ("top.c", False, False), ("Makefile", False, True)]),
    ("whitelist_nested_dir", "/*\n!/src/\n/src/*\n!/src/main/\n",
     [("src/main/app.py", False, False), ("src/test/t.py", False, True), ("README", False, True), ("src", True, False), ("src/main", True, False)]),
    ("dir_star_ignores_children_of_subdirs", "dir/*\n",
     [("dir/sub/f", False, True), ("dir/f", False, True), ("dir", True, False), ("other/dir/f", False, False)]),
    ("comment_and_escaped_hash", "#comment\n\\#notcomment\n",
     [("#comment", False, False), ("#notcomment", False, True), ("comment", False, False)]),
    ("escaped_bang", "\\!bang\n",
     [("!bang", False, True), ("bang", False, False)]),
    ("hash_not_at_start", "a#b\n",
     [("a#b", False, True), ("a", False, False)]),
    ("trailing_spaces_trimmed", "foo   \n",
     [("foo", False, True), ("foo   ", False, False)]),
    ("escaped_trailing_space_kept", "bar\\ \n",
     [("bar ", False, True), ("bar", False, False)]),
    ("escaped_glob_chars", "\\*star\nq\\?\n",
     [("*star", False, True), ("xstar", False, False), ("q?", False, True), ("qa", False, False)]),
    ("question_mark", "?.txt\n",
     [("a.txt", False, True), ("ab.txt", False, False), ("d/a.txt", False, True), (".txt", False, False)]),
    ("bracket_range", "[a-c]*.py\n",
     [("b1.py", False, True), ("d.py", False, False), ("a.py", False, True), ("x/c.py", False, True)]),
    ("bracket_negation", "[!x]y\n[^q]z\n",
     [("zy", False, True), ("xy", False, False), ("az", False, True), ("qz", False, False)]),
    ("bracket_does_not_match_slash", "a[/]b\nc[!x]d\n",
     [("a/b", False, False), ("c/d", False, False)]),
    ("bracket_literal_close", "[]]x\n",
     [("]x", False, True), ("ax", False, False)]),
    ("posix_class", "file[[:digit:]].txt\n",
     [("file1.txt", False, True), ("filex.txt", False, False)]),
    ("dir_only_glob", "*.txt/\n",
     [("a.txt", True, True), ("a.txt", False, False), ("a.txt/inner", False, True)]),
    ("blank_lines_ignored", "\n\n*.tmp\n\n",
     [("x.tmp", False, True), ("x", False, False)]),
    ("dir_only_negation", "*\n!foo/\n",
     [("foo", True, False), ("foo", False, True), ("foo/bar", False, True)]),
    ("double_star_trailing_slash", "foo/**/\n",
     [("foo/a", True, True), ("foo/a/b.txt", False, True), ("foo/c.txt", False, False), ("foo", True, False)]),
    ("case_sensitive", "*.LOG\n",
     [("a.LOG", False, True), ("a.log", False, False)]),
    ("leading_slash_dir_only", "/out/\n",
     [("out", True, True), ("out", False, False), ("a/out", True, False), ("out/x", False, True)]),
    ("anchored_glob_in_middle", "src/*.js\n",
     [("src/a.js", False, True), ("src/lib/a.js", False, False), ("x/src/a.js", False, False)]),
    ("dotfiles", ".*\n!.gitkeep\n",
     [(".env", False, True), ("d/.cache", True, True), ("d/.gitkeep", False, False), ("x.env", False, False)]),
    ("spaces_in_names", "my file.txt\n",
     [("my file.txt", False, True), ("d/my file.txt", False, True), ("my", False, False)]),
    ("negation_under_anchored_star", "/*\n!/keep\n",
     [("keep", False, False), ("keep/x", False, False), ("other", True, True), ("other/x", False, True)]),
    ("triple_star", "***/foo\n",
     [("foo", False, True), ("a/foo", False, True)]),
    ("mixed_realistic", "node_modules/\n*.pyc\n__pycache__/\n/dist\n!dist/\n.env*\n!.env.example\n",
     [("node_modules", True, True), ("pkg/node_modules/x/y.js", False, True), ("a/b.pyc", False, True), ("pkg/__pycache__/m.cpython-311.pyc", False, True), ("dist/app.js", False, False), ("lib/dist/x", False, False), (".env.local", False, True), (".env.example", False, False), ("dist", False, True)]),
]


@pytest.mark.parametrize("name, text, checks", SCENARIOS, ids=[s[0] for s in SCENARIOS])
def test_matches_git(is_ignored, name, text, checks):
    wrong = [(path, is_dir, expected) for path, is_dir, expected in checks
             if bool(is_ignored(text, path, is_dir=is_dir)) is not expected]
    assert not wrong, f"gitignore {text!r}: (path, is_dir, git says ignored) mismatches: {wrong}"


def test_is_dir_defaults_to_false(is_ignored):
    assert not is_ignored("build/\n", "build")


def test_empty_gitignore_ignores_nothing(is_ignored):
    assert not is_ignored("", "a/b/c.txt")
