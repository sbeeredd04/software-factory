"""Tests for scripts/skill_lint.py, run as a subprocess against temp skills."""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
LINT = REPO / "scripts" / "skill_lint.py"

GOOD_DESCRIPTION = "Runs the toy loop for one ticket. Use when the developer says 'run the toy'."


def lint(*paths: Path | str) -> tuple[int, dict]:
    proc = subprocess.run(
        [sys.executable, str(LINT), *map(str, paths)], capture_output=True, text=True,
    )
    return proc.returncode, json.loads(proc.stdout) if proc.stdout.strip() else {}


def codes(result: dict) -> set[str]:
    return {p["code"] for p in result["problems"]}


def make_skill(
    plugin: Path,
    name: str = "toy",
    *,
    front: str | None = None,
    body: str = "Run `factory status` and read references/step.md when that step runs.\n",
    refs: dict[str, str] | None = None,
    eval_case: bool = True,
) -> Path:
    skill = plugin / "skills" / name
    skill.mkdir(parents=True)
    if front is None:
        front = f"name: {name}\ndescription: {GOOD_DESCRIPTION}\nallowed-tools: Bash(factory *)\n"
    (skill / "SKILL.md").write_text(f"---\n{front}---\n\n{body}", encoding="utf-8")
    for rel, text in (refs if refs is not None else {"references/step.md": "Do the step.\n"}).items():
        (skill / rel).parent.mkdir(parents=True, exist_ok=True)
        (skill / rel).write_text(text, encoding="utf-8")
    if eval_case:
        case = plugin / "evals" / f"{name}-trigger-positive"
        case.mkdir(parents=True, exist_ok=True)
        (case / "prompt.md").write_text("Please run the toy.\n", encoding="utf-8")
    return skill


@pytest.fixture
def plugin(tmp_path: Path) -> Path:
    root = tmp_path / "plugin"
    root.mkdir()
    return root


def test_clean_skill_passes(plugin: Path) -> None:
    make_skill(plugin)
    assert lint(plugin) == (0, {"ok": True, "problems": []})


def test_skill_dir_passed_directly(plugin: Path) -> None:
    skill = make_skill(plugin)
    assert lint(skill)[0] == 0


def test_plugin_without_skills_is_ok(plugin: Path) -> None:
    (plugin / "skills").mkdir()
    assert lint(plugin) == (0, {"ok": True, "problems": []})


def test_nonexistent_path_fails(tmp_path: Path) -> None:
    code, result = lint(tmp_path / "nope")
    assert (code, codes(result)) == (1, {"not_found"})


def test_plugin_manifest_without_skills_is_ok(plugin: Path) -> None:
    (plugin / ".claude-plugin").mkdir()
    (plugin / ".claude-plugin" / "plugin.json").write_text('{"name": "p"}\n', encoding="utf-8")
    assert lint(plugin) == (0, {"ok": True, "problems": []})


def test_skill_folder_without_skill_md(plugin: Path) -> None:
    (plugin / "skills" / "empty").mkdir(parents=True)
    code, result = lint(plugin)
    assert (code, codes(result)) == (1, {"no_skill_md"})


def test_no_args_is_usage_error() -> None:
    proc = subprocess.run([sys.executable, str(LINT)], capture_output=True, text=True)
    assert proc.returncode == 2


def test_missing_frontmatter(plugin: Path) -> None:
    skill = plugin / "skills" / "toy"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("# Toy\n", encoding="utf-8")
    assert "frontmatter_invalid" in codes(lint(plugin)[1])


def test_unclosed_frontmatter(plugin: Path) -> None:
    skill = plugin / "skills" / "toy"
    skill.mkdir(parents=True)
    (skill / "SKILL.md").write_text("---\nname: toy\n", encoding="utf-8")
    assert "frontmatter_invalid" in codes(lint(plugin)[1])


def test_missing_name_and_description(plugin: Path) -> None:
    make_skill(plugin, front="allowed-tools: Bash(factory *)\n")
    assert {"name_missing", "description_missing"} <= codes(lint(plugin)[1])


def test_name_must_equal_folder(plugin: Path) -> None:
    make_skill(plugin, front=f"name: other\ndescription: {GOOD_DESCRIPTION}\n")
    assert "name_mismatch" in codes(lint(plugin)[1])


def test_description_needs_use_when(plugin: Path) -> None:
    make_skill(plugin, front="name: toy\ndescription: Runs the toy loop.\n")
    assert "missing_use_when" in codes(lint(plugin)[1])


def test_use_when_must_sit_in_description(plugin: Path) -> None:
    front = "name: toy\ndescription: Runs the toy loop.\nwhen_to_use: Use when asked.\n"
    make_skill(plugin, front=front)
    assert "missing_use_when" in codes(lint(plugin)[1])


@pytest.mark.parametrize("front", [
    "name: toy\ndescription: Runs the loop: one ticket. Use when asked.\n",
    "name: toy\ndescription: Runs ticket #1 only. Use when asked.\n",
    "name: toy\ndescription: Runs the loop.\n  Use when asked: now.\n",
])
def test_unquoted_yaml_specials_are_invalid(plugin: Path, front: str) -> None:
    make_skill(plugin, front=front)
    assert "frontmatter_invalid" in codes(lint(plugin)[1])


def test_quoted_value_with_colon_passes(plugin: Path) -> None:
    make_skill(plugin, front='name: toy\ndescription: "Runs the loop: one ticket. Use when asked."\n')
    assert lint(plugin)[0] == 0


def test_description_plus_when_to_use_limit(plugin: Path) -> None:
    front = f"name: toy\ndescription: {GOOD_DESCRIPTION}\nwhen_to_use: {'x' * 1500}\n"
    make_skill(plugin, front=front)
    assert "description_too_long" in codes(lint(plugin)[1])


def test_description_at_limit_passes(plugin: Path) -> None:
    padding = "y" * (1536 - len(GOOD_DESCRIPTION) - 1)
    make_skill(plugin, front=f"name: toy\ndescription: {GOOD_DESCRIPTION} {padding}\n")
    assert lint(plugin)[0] == 0


def test_folded_block_description_parses(plugin: Path) -> None:
    front = (
        "name: toy\ndescription: >-\n  Runs the toy loop: one ticket.\n"
        "  Use when the developer says 'run the toy'.\n"
    )
    make_skill(plugin, front=front)
    assert lint(plugin)[0] == 0


def test_quoted_description_parses(plugin: Path) -> None:
    make_skill(plugin, front=f'name: toy\ndescription: "{GOOD_DESCRIPTION}"\n')
    assert lint(plugin)[0] == 0


def test_skill_md_at_line_limit_passes(plugin: Path) -> None:
    front = f"name: toy\ndescription: {GOOD_DESCRIPTION}\n"
    make_skill(plugin, front=front, body="line\n" * (120 - 5))
    assert lint(plugin)[0] == 0


def test_skill_md_line_limit(plugin: Path) -> None:
    make_skill(plugin, body="line\n" * 120)
    assert "too_long" in codes(lint(plugin)[1])


def test_missing_reference(plugin: Path) -> None:
    make_skill(plugin, body="Read references/absent.md first.\n", refs={})
    assert "missing_reference" in codes(lint(plugin)[1])


def test_reference_placeholder_is_ignored(plugin: Path) -> None:
    make_skill(plugin, body="Read references/<step>.md for each step.\n", refs={})
    assert lint(plugin)[0] == 0


def test_plugin_level_reference_resolves(plugin: Path) -> None:
    (plugin / "references").mkdir()
    (plugin / "references" / "principles.md").write_text("P\n", encoding="utf-8")
    body = "Read ../../references/principles.md or ${CLAUDE_PLUGIN_ROOT}/references/principles.md.\n"
    make_skill(plugin, body=body, refs={})
    assert lint(plugin)[0] == 0


def test_sibling_reference_resolves(plugin: Path) -> None:
    make_skill(plugin, "other-skill", refs={"references/examples.md": "Examples.\n"},
               body="Read references/examples.md.\n")
    make_skill(plugin, body="Read `../other-skill/references/examples.md`.\n")
    assert lint(plugin) == (0, {"ok": True, "problems": []})


def test_missing_sibling_reference_is_not_masked_by_local_file(plugin: Path) -> None:
    make_skill(plugin, "other-skill", body="No references here.\n", refs={})
    missing = "../other-skill/references/step.md"
    make_skill(plugin, body=f"Read references/step.md and {missing}.\n")
    code, result = lint(plugin)
    assert (code, codes(result)) == (1, {"missing_reference"})
    assert missing in result["problems"][0]["message"]


@pytest.mark.parametrize("prefix", ["../../", "branch/../", "../missing//../"])
def test_an_extra_parent_does_not_resolve_to_a_sibling(plugin: Path, prefix: str) -> None:
    make_skill(plugin, "other-skill")
    link = prefix + "other-skill/references/step.md"
    make_skill(plugin, body=f"Read ../other-skill/references/step.md and {link}.\n")
    code, result = lint(plugin)
    assert (code, codes(result)) == (1, {"missing_reference"})
    assert link in result["problems"][0]["message"]


def test_sibling_reference_cannot_escape_references(plugin: Path) -> None:
    make_skill(plugin, "other-skill")
    make_skill(plugin, body="Read ../other-skill/references/../SKILL.md.\n")
    assert "missing_reference" in codes(lint(plugin)[1])


@pytest.mark.parametrize("target", ["loop.md", "../SKILL.md"])
def test_sibling_link_must_resolve_inside_its_references(plugin: Path, target: str) -> None:
    other = make_skill(plugin, "other-skill")
    link = "../other-skill/references/loop.md"
    skill = make_skill(plugin, body=f"Read {link}.\n")
    try:
        (other / "references" / "loop.md").symlink_to(target)
    except OSError:
        pytest.skip("symlinks unavailable")
    code, result = lint(skill)
    assert (code, codes(result)) == (1, {"missing_reference"})
    assert link in result["problems"][0]["message"]


def test_emoji_in_skill(plugin: Path) -> None:
    make_skill(plugin, body="Done \U0001F680 now.\n")
    assert "emoji" in codes(lint(plugin)[1])


def test_emoji_in_reference(plugin: Path) -> None:
    make_skill(plugin, refs={"references/step.md": "Check \u2705 this.\n"})
    assert "emoji" in codes(lint(plugin)[1])


def test_arrows_and_dashes_are_not_emoji(plugin: Path) -> None:
    make_skill(plugin, body="Plan \u2192 build \u2014 then read references/step.md.\n")
    assert lint(plugin)[0] == 0


@pytest.mark.parametrize("text", [
    "If it fails, ask the user to run `factory doctor`.\n",
    "Ask the developer to run the tests.\n",
    "Tell the developer to type `! npm test`.\n",
    "! npm test\n",
])
def test_asks_to_run_is_flagged(plugin: Path, text: str) -> None:
    make_skill(plugin, body=text)
    assert "asks_to_run" in codes(lint(plugin)[1])


def test_asks_to_run_in_reference(plugin: Path) -> None:
    make_skill(plugin, refs={"references/step.md": "Ask the user to run the build.\n"})
    assert "asks_to_run" in codes(lint(plugin)[1])


@pytest.mark.parametrize("text", [
    "Current branch: !`git branch --show-current`\n",
    "![diagram](references/step.md)\n",
    "Check that a != b.\n",
    "Ask the developer one focused question.\n",
    "Never ask the developer to run a command.\n",
    "Do not ask the user to run anything; run it yourself.\n",
    "Ask the developer to type the ticket id.\n",
])
def test_legitimate_bang_and_ask_are_not_flagged(plugin: Path, text: str) -> None:
    make_skill(plugin, body=text)
    assert "asks_to_run" not in codes(lint(plugin)[1])


def test_missing_eval_case_is_warning_only(plugin: Path) -> None:
    make_skill(plugin, eval_case=False)
    code, result = lint(plugin)
    assert (code, result["ok"], [(p["code"], p["level"]) for p in result["problems"]]) == (
        0, True, [("no_eval_cases", "warn")],
    )


def test_eval_case_found_by_mention(plugin: Path) -> None:
    make_skill(plugin, eval_case=False)
    case = plugin / "evals" / "routing"
    case.mkdir(parents=True)
    (case / "prompt.md").write_text("Expect plugin:toy to fire.\n", encoding="utf-8")
    assert lint(plugin) == (0, {"ok": True, "problems": []})


def test_eval_case_for_other_skill_does_not_count(plugin: Path) -> None:
    make_skill(plugin, eval_case=False)
    case = plugin / "evals" / "other-trigger"
    case.mkdir(parents=True)
    (case / "prompt.md").write_text("Something else.\n", encoding="utf-8")
    assert "no_eval_cases" in codes(lint(plugin)[1])


def test_bare_bash_allowed_tools_warns(plugin: Path) -> None:
    make_skill(plugin, front=f"name: toy\ndescription: {GOOD_DESCRIPTION}\nallowed-tools: Bash\n")
    code, result = lint(plugin)
    assert (code, codes(result)) == (0, {"broad_allowed_tools"})


def test_several_paths_aggregate(tmp_path: Path) -> None:
    first, second = tmp_path / "a", tmp_path / "b"
    make_skill(first)
    make_skill(second, front="name: wrong\ndescription: No trigger.\n")
    code, result = lint(first, second)
    assert (code, codes(result)) == (1, {"name_mismatch", "missing_use_when"})
