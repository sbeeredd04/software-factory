"""context-size: the R6 baseline measure (ARCHITECTURE.md AD-12)."""

from __future__ import annotations

from pathlib import Path

import pytest

from factory_cli import context
from factory_cli.project import NOT_SET_UP
from factory_cli.common import FactoryError

STATUS = len(NOT_SET_UP.encode("utf-8")) + 1  # the line a project without setup prints, plus newline

FOLDED_SKILL = """---
name: alpha
description: >-
  Runs the alpha step.
  Use when asked.
when_to_use: "after setup"
---
# Alpha

Body text.
"""

QUOTED_SKILL = """---
name: beta
description: 'It''s beta'
---
Beta body.
"""


def make_plugin(root: Path) -> Path:
    (root / "skills" / "alpha" / "references").mkdir(parents=True)
    (root / "skills" / "alpha" / "SKILL.md").write_text(FOLDED_SKILL, encoding="utf-8")
    (root / "skills" / "alpha" / "references" / "step.md").write_text("x" * 40, encoding="utf-8")
    (root / "skills" / "beta").mkdir(parents=True)
    (root / "skills" / "beta" / "SKILL.md").write_text(QUOTED_SKILL, encoding="utf-8")
    (root / "references" / "deep").mkdir(parents=True)
    (root / "references" / "deep" / "shared.md").write_text("y" * 25, encoding="utf-8")
    return root


def body_of(text: str) -> str:
    return text.split("---\n", 2)[2]


def test_folded_description_joins_with_spaces():
    fields, _ = context.parse_frontmatter(FOLDED_SKILL)
    assert fields["description"] == "Runs the alpha step. Use when asked."


def test_double_quoted_value_unwrapped():
    fields, _ = context.parse_frontmatter(FOLDED_SKILL)
    assert fields["when_to_use"] == "after setup"


def test_single_quoted_value_unescapes_doubled_quote():
    fields, _ = context.parse_frontmatter(QUOTED_SKILL)
    assert fields["description"] == "It's beta"


def test_literal_block_keeps_newlines():
    fields, _ = context.parse_frontmatter("---\ndescription: |\n  one\n  two\n---\n")
    assert fields["description"] == "one\ntwo"


def test_no_frontmatter_is_all_body():
    assert context.parse_frontmatter("# Just body\n") == ({}, "# Just body\n")


def test_unclosed_frontmatter_raises():
    with pytest.raises(ValueError):
        context.parse_frontmatter("---\ndescription: x\n")


def test_cli_reports_start_and_full(tmp_path, project, cli):
    root = make_plugin(tmp_path / "plugin")
    code, data, _ = cli(project, "context-size", "--plugin-root", str(root))
    desc = len("Runs the alpha step. Use when asked.") + len("after setup") + len("It's beta")
    bodies = len(body_of(FOLDED_SKILL)) + len(body_of(QUOTED_SKILL))
    assert code == 0
    assert data["status_bytes"] == STATUS
    assert data["start_bytes"] == STATUS + desc
    assert data["full_bytes"] == STATUS + desc + bodies + 40 + 25


def test_cli_lists_each_skill(tmp_path, project, cli):
    root = make_plugin(tmp_path / "plugin")
    _, data, _ = cli(project, "context-size", "--plugin-root", str(root))
    assert data["skills"] == [
        {"name": "alpha", "description_bytes": 47,
         "body_bytes": len(body_of(FOLDED_SKILL)), "reference_bytes": 40},
        {"name": "beta", "description_bytes": 9,
         "body_bytes": len(body_of(QUOTED_SKILL)), "reference_bytes": 0},
    ]


def test_utf8_counted_in_bytes(tmp_path):
    skill = tmp_path / "skills" / "gamma" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\nname: gamma\ndescription: café\n---\n", encoding="utf-8")
    assert context.measure(tmp_path)["skills"][0]["description_bytes"] == 5


def test_empty_plugin_counts_only_status_line(tmp_path):
    result = context.measure(tmp_path)
    assert (result["status_bytes"], result["start_bytes"], result["full_bytes"]) == (STATUS, STATUS, STATUS)


def test_missing_plugin_root_refused(tmp_path, project, cli):
    code, data, _ = cli(project, "context-size", "--plugin-root", str(tmp_path / "nope"))
    assert (code, data["error"]["code"]) == (1, "not_found")


def test_bad_frontmatter_refused(tmp_path):
    skill = tmp_path / "skills" / "bad" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_text("---\ndescription: x\n", encoding="utf-8")
    with pytest.raises(FactoryError) as err:
        context.measure(tmp_path)
    assert err.value.code == "corrupt_frontmatter"


def test_default_root_is_this_plugin(project, cli):
    code, data, _ = cli(project, "context-size")
    assert code == 0 and data["start_bytes"] > data["status_bytes"] == STATUS


def test_status_bytes_follow_the_real_line(tmp_path, project, cli):
    state = project / ".factory"
    (state / "runs").mkdir(parents=True)
    (state / "installed.json").write_text('{"schema": 1, "core_version": "9.9.9", "settings_added": {}}')
    code, status, _ = cli(project, "status")
    _, data, _ = cli(project, "context-size", "--plugin-root", str(make_plugin(tmp_path / "plugin")))
    assert data["status_bytes"] == len(status["line"].encode("utf-8")) + 1 != STATUS


def test_quoted_value_wrapped_across_lines():
    fields, _ = context.parse_frontmatter('---\ndescription: "Runs it\n  when asked"\n---\n')
    assert fields["description"] == "Runs it when asked"


def test_plain_value_starting_on_next_line():
    fields, _ = context.parse_frontmatter("---\ndescription:\n  one\n  two\n---\n")
    assert fields["description"] == "one two"


def test_non_utf8_skill_refused(tmp_path):
    skill = tmp_path / "skills" / "bin" / "SKILL.md"
    skill.parent.mkdir(parents=True)
    skill.write_bytes(b"---\ndescription: \xff\n---\n")
    with pytest.raises(FactoryError) as err:
        context.measure(tmp_path)
    assert err.value.code == "corrupt_frontmatter"
