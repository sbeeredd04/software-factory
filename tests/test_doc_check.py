"""Tests for scripts/doc_check.py. Temp trees only; the real tree is check.sh."""

from __future__ import annotations

import importlib.util
from pathlib import Path

REPO = Path(__file__).resolve().parent.parent


def load_checker():
    spec = importlib.util.spec_from_file_location("doc_check", REPO / "scripts" / "doc_check.py")
    module = importlib.util.module_from_spec(spec)
    assert spec.loader is not None
    spec.loader.exec_module(module)
    return module


doc_check = load_checker()


def test_broken_relative_link_is_reported(tmp_path: Path):
    page = tmp_path / "docs"
    page.mkdir()
    (page / "a.md").write_text("See [gone](missing.md) and [web](https://example.com).\n", encoding="utf-8")
    problems = doc_check.check_links(tmp_path, [page / "a.md"])
    assert any("missing.md" in problem for problem in problems)
    assert not any("example.com" in problem for problem in problems)


def test_heading_anchor_resolves(tmp_path: Path):
    page = tmp_path / "guide.md"
    page.write_text("# Guide\n\n## The loop (C5)\n\nSee [loop](#the-loop-c5).\n", encoding="utf-8")
    assert doc_check.check_links(tmp_path, [page]) == []




def test_skill_marker_matches_directories(tmp_path: Path):
    skill = tmp_path / "plugins" / "factory" / "skills" / "start"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Start\n", encoding="utf-8")
    page = tmp_path / "docs.md"
    page.write_text(
        "<!-- check:skills plugins/factory/skills -->\n`start`\n<!-- /check:skills -->\n",
        encoding="utf-8",
    )
    assert doc_check.check_skills(tmp_path, [page]) == []
    page.write_text(
        "<!-- check:skills plugins/factory/skills -->\n`other`\n<!-- /check:skills -->\n",
        encoding="utf-8",
    )
    assert doc_check.check_skills(tmp_path, [page])


def test_cli_table_matches_help(tmp_path: Path):
    page = tmp_path / "spine.md"
    page.write_text(
        "<!-- check:cli -->\n"
        "| Command | Effect |\n"
        "| --- | --- |\n"
        "| `doctor` | check |\n"
        "| `config show` | read |\n"
        "<!-- /check:cli -->\n",
        encoding="utf-8",
    )

    def help_text(args: list[str]) -> str:
        if args == []:
            return "usage: factory {config,doctor}\n"
        if args == ["config"]:
            return "usage: factory config {show}\n"
        return "usage: factory doctor\n"

    assert doc_check.check_cli(tmp_path, [page], help_text) == []
    page.write_text(
        "<!-- check:cli -->\n| `doctor` | check |\n<!-- /check:cli -->\n",
        encoding="utf-8",
    )
    assert doc_check.check_cli(tmp_path, [page], help_text)


def test_line_budget(tmp_path: Path):
    (tmp_path / "CLAUDE.md").write_text("line\n" * 201, encoding="utf-8")
    problems = doc_check.check_budgets(tmp_path)
    assert any("CLAUDE.md" in problem for problem in problems)

