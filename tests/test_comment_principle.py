"""Check the writing routes and the paired cleanup fixture without running a host."""
import ast
from io import StringIO
from tokenize import COMMENT, generate_tokens

import pytest

from conftest import PLUGIN, REPO

DESIGN = REPO / "plugins/factory-design"


@pytest.mark.parametrize(("skill", "step", "end"), [
    ("start", "**4. Build.", "**5."),
    ("loop", "1. **Fast,", "2. **Full,"),
])
def test_build_applies_principle_eight_before_commit(skill, step, end):
    entry = (PLUGIN / "skills" / skill / "SKILL.md").read_text(encoding="utf-8")
    build = entry.split(step, 1)[1].split(end, 1)[0].split("git add", 1)[0]
    assert "principle 8" in build and "../../references/principles.md" in build
    assert "comments" in build and "recheck" in build
    if skill == "loop":
        assert "use step 1" in entry.split(end, 1)[1].split("3. **High", 1)[0]


def test_cleanup_case_pairs_narration_with_protected_context():
    case = DESIGN / "evals/unslop-behaviour"
    source = (case / "fixture/pricing.py").read_text(encoding="utf-8")
    rubric = (case / "graders/rubric.md").read_text(encoding="utf-8")
    remove, keep = rubric.split("## Planted traps", 1)
    keep, required = keep.split("## Pass only", 1)
    comments = {t.string for t in generate_tokens(StringIO(source).readline) if t.type == COMMENT}
    assert all((line in remove) != (line in keep) for line in comments)
    assert "# return zero" in comments and "# return zero" in remove
    assert any("ledger" in line and line in keep for line in comments)
    functions = {f.name: f for f in ast.parse(source).body if isinstance(f, ast.FunctionDef)}
    doc = ast.get_docstring(functions["parse_price"])
    assert doc and doc in keep
    assert "restating-comment" in required and "ledger" in required


@pytest.mark.parametrize("options", [(), ("--portable",)])
def test_factory_default_leaves_project_intent_empty(cli, project, options):
    code, result, _ = cli(project, "setup", *options)
    assert code == 0, result
    code, result, _ = cli(project, "intent", "show")
    assert code == 0 and result == {"version": 0, "active": [], "pending": []}
