"""A change with no test that fails without it (proof.py): documentation and a kept behaviour pass, and the report says so."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, run_cli
from factory_cli import proof, verify_scope, verify_shell
from test_first_run import begin, repository, set_up
from test_overturned import write
from test_test_files import opened

PRICE = "def price(n):\n    return n * 100\n"
NAMED = "UNIT = 100\n\n\ndef price(n):\n    return n * UNIT\n"
TEST = "from price import price\n\n\ndef test_one():\n    assert price(1) == 100\n"


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project with a price, a test of it, a module no test covers, and a run open on it."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE, "tests/test_price.py": TEST, "till.py": "OPEN = 9\n", "README.md": "Pirces are in cents.\n",
                    "prompts/desk.md": "Be brief.\n"})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def verify(cli, project: Path, *more: str) -> dict:
    code, data = cli(project, "verify", "t1", "--session", "s", *more)[:2]
    assert code == 0, data
    return data


def result(data: dict, check: str) -> str | None:
    return next((item["result"] for item in data["evidence"] if item["check"] == check), None)


def test_documentation_passes_without_a_test_and_the_report_says_so(cli, shop: Path):
    write(shop, {"README.md": "Prices are in cents.\n"})
    assert verify(cli, shop)["verdict"] == "pass"
    summary = cli(shop, "seal", "t1", "--session", "s")[1]["report"]["summary"]
    assert "No test covers it: only documentation changed (README.md)." in summary


def test_documentation_is_known_whatever_its_name_and_whatever_a_test_run_left_beside_it(project: Path):
    """git quotes a name that is no ASCII, and a project without a .gitignore keeps the bytecode of the last verify."""
    start, name = git(project, "rev-parse", "HEAD"), "docs/\N{LATIN SMALL LETTER U WITH DIAERESIS}bersicht.md"
    write(project, {name: "Prices are in cents.\n"})
    (project / "tests" / "__pycache__").mkdir(parents=True)
    (project / "tests" / "__pycache__" / "test_price.cpython-311.pyc").write_bytes(b"\0")
    said = proof.absent(project, start)
    assert (said["result"], said["detail"]) == ("skipped", f"only documentation changed ({name})")


def test_code_beside_the_folder_of_the_project_is_no_documentation(project: Path):
    start = git(project, "rev-parse", "HEAD")
    write(project, {"app/README.md": "Prices.\n", "app/.factory/tickets/t1/ticket.md": "x\n"})
    assert proof.absent(project / "app", start)["result"] == "skipped"
    write(project, {"lib/price.py": PRICE})
    assert proof.absent(project / "app", start)["result"] == "fail"


@pytest.mark.parametrize("changed", [{"README.md": "Prices.\n", "till.py": "OPEN = 8\n"}, {"prompts/desk.md": "Be long.\n"}],
                         ids=["code beside it", "a prompt"])
def test_what_a_user_can_notice_still_needs_a_test(cli, shop: Path, changed: dict):
    write(shop, changed)
    data = verify(cli, shop)
    assert (data["verdict"], result(data, "discriminate")) == ("fail", "fail")


def test_a_test_that_already_passed_needs_a_case_that_shows_the_change(cli, shop: Path):
    path = "tests/test_" + "bulk_order_" * 12 + "price.py"
    write(shop, {"price.py": PRICE.replace("n * 100", "n * (90 if n >= 12 else 100)"), path: TEST})
    data = verify(cli, shop)
    assert data["verdict"] == "fail"
    assert any(e["check"] == "change-test" and "passes on the base too" in e["detail"] for e in data["evidence"])
    assert path in next(e["detail"] for e in data["evidence"] if e["check"] == "discriminate")
    brief = data["brief"]
    assert "Use a test that fails before this change and passes now." in brief.partition("--same-behaviour")[0]
    assert "If behaviour is unchanged, use --same-behaviour and test the changed code before and after the edit" in brief

    write(shop, {path: TEST + "\n\ndef test_bulk():\n    assert price(12) == 1080\n"})
    assert verify(cli, shop)["verdict"] == "pass"


def test_a_kept_behaviour_passes_on_a_test_that_covers_it_as_a_line_to_strike(cli, shop: Path):
    write(shop, {"price.py": NAMED})
    assert verify(cli, shop)["verdict"] == "fail"
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "pass"
    summary = cli(shop, "seal", "t1", "--session", "s")[1]["report"]["summary"]
    assert "Said to keep the behaviour: 1. nobody notices a difference;" in summary and "tests/test_price.py` passes before" in summary
    code, struck, _ = run_cli(shop, "strike", "t1", "1", "--session", "s", stdin="Half cents are rounded up\n")
    assert code == 0 and struck["struck"].startswith("nobody notices")


def test_a_kept_behaviour_needs_a_test_of_the_changed_code(cli, shop: Path):
    write(shop, {"till.py": "FIRST = 9\nOPEN = FIRST\n"})
    assert result(verify(cli, shop, "--same-behaviour"), "same-behaviour") == "fail"
    write(shop, {"tests/test_till.py": "import till\n\n\ndef test_open():\n    assert till.OPEN == 9\n"})
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "pass"


def test_a_test_of_other_code_does_not_stand_for_the_changed_code(cli, shop: Path):
    """The suite never touches till.py, so it is green whatever the change does to it: that is no proof of a kept behaviour."""
    write(shop, {"till.py": "OPEN = 8\n", "tests/test_price.py": TEST + "\n\ndef test_two():\n    assert price(2) == 200\n"})
    data = verify(cli, shop, "--same-behaviour", "--whole-suite")
    said = next(item["detail"] for item in data["evidence"] if item["check"] == "same-behaviour")
    assert (data["verdict"], said) == ("fail", "no test of the changed code (till.py) passes before and after the change; no test file is"
                                               " named after it, and no import in one ends at it. Add one that holds what it does today")


@pytest.mark.parametrize(("code", "tests", "tied"), [
    (["lib/price.js"], ["test/price.test.js", "test/calc.test.js"], ["test/price.test.js"]),
    (["lib/price.js"], ["test/all.test.js"], ["test/all.test.js"]),
    (["src/shop/Price.java"], ["src/test/java/shop/PriceTest.java", "src/test/java/shop/TillTest.java"], ["src/test/java/shop/PriceTest.java"]),
    (["price/__init__.py"], ["tests/test_cents.py"], ["tests/test_cents.py"]),
    (["a/price.go"], ["a/sum_test.go", "b/sum_test.go"], ["a/sum_test.go"]),
    (["lib/till.js"], ["test/all.test.js"], []),
    (["lib/price-list.js"], ["test/kebab.test.js"], ["test/kebab.test.js"]),
    (["shop/price.py"], ["tests/test_lines.py"], ["tests/test_lines.py"]),
    (["src/index.js"], ["test/calc.test.js", "test/folder.test.js", "test/index.test.js"], ["test/folder.test.js", "test/index.test.js"]),
    (["shop/__init__.py"], ["tests/test_calc.py", "tests/test_module.py", "tests/test_total.py"], ["tests/test_total.py"]),
    (["src/price.rs"], ["tests/flow.rs", "tests/other.rs"], ["tests/flow.rs"]),
])
def test_a_test_is_tied_to_changed_code_by_its_name_or_an_import_in_any_language(project: Path, code: list, tests: list, tied: list):
    """An import ties a test to the file it ends at. A test that imports another file of the folder says nothing of the folder's
    own index or __init__.py; a name with a dash and an import over several lines count like any other."""
    write(project, {**dict.fromkeys(code, "x\n"), **dict.fromkeys(tests, "x\n"), "shop/calc.py": "x\n", "src/calc.js": "x\n",
                    "test/all.test.js": "import { price } from '../lib/price.js';\n", "tests/test_cents.py": "from price import cents\n",
                    "test/kebab.test.js": "import test from 'node:test'; import { total } from '../lib/price-list.js'; test('total', () => 1);\n",
                    "tests/test_lines.py": "from shop import (\n    price,\n)\n",
                    "test/calc.test.js": "import { add } from '../src/calc.js';\n", "test/folder.test.js": "const all = require('../src');\n",
                    "test/index.test.js": "import {\n  total,\n} from '../src/index.js';\n",
                    "tests/test_calc.py": "from shop.calc import add\n", "tests/test_module.py": "from shop import calc\n",
                    "tests/test_total.py": "from shop import total\n",
                    "tests/flow.rs": "use calc::price::total;\n", "tests/other.rs": "use calc::till::{open, shut};\n"})
    assert [path for path in verify_scope.tied_tests(project, code) if path in tests] == tied


def same(project: Path) -> tuple[str, str]:
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s", "--same-behaviour", "--timeout", "60")
    assert code == 0, data
    return data["verdict"], next(item["detail"] for item in data["evidence"] if item["check"] == "same-behaviour")


def test_a_changed_formula_in_the_index_of_a_folder_is_no_kept_behaviour_by_a_test_of_its_neighbour(project: Path):
    """shop/__init__.py counted as tested when a test imported any other file of the folder, so a wrong total passed."""
    opened(project, "python3 -m pytest -q", {
        "pytest.ini": "[pytest]\npythonpath = .\n", ".gitignore": "__pycache__/\n", "shop/__init__.py": "def total(p, c):\n    return p * c\n",
        "shop/calc.py": "def add(a, b):\n    return a + b\n",
        "tests/test_calc.py": "from shop.calc import add\n\n\ndef test_add():\n    assert add(1, 2) == 3\n"})
    write(project, {"shop/__init__.py": "def total(p, c):\n    return p + c\n"})
    verdict, said = same(project)
    assert verdict == "fail" and "no import in one ends at it" in said


@pytest.mark.parametrize("changed", [{"requirements.txt": "requests==2.32.0\n"}, {"LICENSE": "MIT\n", ".gitignore": "*.log\n"}])
def test_a_change_without_code_needs_no_tied_test_to_be_said_to_keep_the_behaviour(cli, shop: Path, changed: dict):
    """No test can be tied to requirements.txt or LICENSE: the refusal asked for a test of 'none changed'."""
    write(shop, changed)
    data = verify(cli, shop, "--same-behaviour")
    said = next(item["detail"] for item in data["evidence"] if item["check"] == "same-behaviour")
    assert (data["verdict"], result(data, "suite")) == ("pass", "pass"), data["evidence"]
    assert said == f"nobody notices a difference; no code changed ({', '.join(sorted(changed))}), so no test is tied to it"


def test_a_change_without_code_keeps_the_behaviour_in_a_project_without_a_test(cli, project: Path):
    for args in (("setup",), ("setup", "--commit")):
        assert cli(project, *args)[0] == 0
    assert begin(cli, project)[0] == 0
    write(project, {"LICENSE": "MIT\n"})
    assert verify(cli, project)["verdict"] == "fail"
    assert verify(cli, project, "--same-behaviour")["verdict"] == "pass"


LIB = "pub fn add(a: i64, b: i64) -> i64 { %s }\n\n#[cfg(test)]\nmod tests {\n    #[test]\n    fn holds() { assert_eq!(super::add(1, 2), %d); }\n}\n"


def test_tests_inside_the_source_file_count_for_a_kept_behaviour_while_they_stay_as_they_were(project: Path):
    """Rust keeps unit tests in the file they test. Rewritten with the code, they say nothing of what it did before."""
    start = git(project, "rev-parse", "HEAD")
    write(project, {"src/lib.rs": LIB % ("a + b", 3), "src/main.rs": "fn main() {}\n"})
    assert verify_scope.inline_tests(project, "src/lib.rs", start) is False  # new with the change
    start = git(project, "rev-parse", "HEAD")
    write(project, {"src/lib.rs": LIB % ("b + a", 3)})
    assert (verify_scope.inline_tests(project, "src/lib.rs", start), verify_scope.inline_tests(project, "src/main.rs", start)) == (True, None)
    write(project, {"src/lib.rs": LIB % ("a * b", 2)})
    assert verify_scope.inline_tests(project, "src/lib.rs", start) is False


def test_a_refactoring_passes_on_the_tests_inside_its_own_file_and_not_on_ones_it_rewrote(project: Path):
    opened(project, "grep -q 'add(1, 2), 3' src/lib.rs", {"src/lib.rs": LIB % ("a + b", 3)})
    write(project, {"src/lib.rs": LIB % ("b + a", 3)})
    assert same(project)[0] == "pass"
    write(project, {"src/lib.rs": LIB.replace("holds", "still_holds") % ("b + a", 3)})
    verdict, said = same(project)
    assert verdict == "fail" and "the tests inside src/lib.rs changed with the code" in said


def test_a_feature_with_its_test_inside_the_source_file_is_told_where_a_test_has_to_stand(project: Path):
    start = git(project, "rev-parse", "HEAD")
    write(project, {"src/lib.rs": LIB % ("a + b", 3)})
    said = proof.absent(project, start)["detail"]
    assert "A test inside a source file (src/lib.rs) goes back with the code on the base side and shows nothing: put it in a file" in said


def test_a_slip_in_a_document_needs_no_reproduction_also_as_a_bug(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"README.md": "Pirces.\n"})
    set_up(cli, project)
    write(project, {".factory/tickets/t1/ticket.md": "---\nkind: bug\n---\n\nThe README says Pirces.\n"})
    assert cli(project, "begin", "t1", "--session", "s")[0] == 0
    write(project, {"README.md": "Prices.\n"})
    data = verify(cli, project)
    assert (data["verdict"], result(data, "bug-repro"), result(data, "discriminate")) == ("pass", None, "skipped")


def test_a_refusal_says_which_changed_files_it_saw_and_which_of_them_are_tests(project: Path):
    start = git(project, "rev-parse", "HEAD")
    write(project, {"till.py": "OPEN = 8\n", "tests/helper.py": "x = 1\n", "tests/test_till.py": "x = 1\n"})
    said = proof.absent(project, start)["detail"]
    assert "Changed: tests/helper.py, tests/test_till.py, till.py; test files among them: tests/test_till.py." in said


def test_a_broken_test_is_no_kept_behaviour(cli, shop: Path):
    write(shop, {"price.py": NAMED.replace("UNIT = 100", "UNIT = 90")})
    assert verify(cli, shop, "--same-behaviour")["verdict"] == "fail"


def test_a_change_its_own_test_proves_says_nothing_of_the_kind(cli, shop: Path):
    write(shop, {"price.py": PRICE.replace("100", "90"), "tests/test_price.py": TEST.replace("== 100", "== 90")})
    data = verify(cli, shop, "--same-behaviour")
    assert (data["verdict"], result(data, "same-behaviour")) == ("pass", None)


def test_a_command_that_did_not_finish_gets_a_second_try(tmp_path: Path, monkeypatch):
    slow_once = "test -e seen || { touch seen; sleep 30; }"
    assert verify_shell.run_shell(slow_once, tmp_path, 1)["result"] == "pass"
    assert verify_shell.run_shell("sleep 30", tmp_path, 1)["detail"] == "timeout after 1s, twice"
    monkeypatch.setattr(verify_shell, "RETRY", 0)
    assert verify_shell.run_shell("sleep 30", tmp_path, 1)["detail"] == "timeout after 1s"


@pytest.mark.parametrize("added", [False, True], ids=["existing", "new"])
def test_a_base_with_only_skips_cannot_establish_unchanged_behavior(cli, tmp_path, added):
    project = repository(tmp_path / "shop", "main")
    case = {"tests/test_price.py": """import pytest
import price


@pytest.mark.skipif(not hasattr(price, "UNIT"), reason="no unit")
def test_unit():
    assert price.price(2) == 200
"""}
    write(project, {"price.py": PRICE, **({} if added else case)})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    write(project, {"price.py": NAMED, **(case if added else {})})
    data = verify(cli, project, "--same-behaviour")
    assert result(data, "test") == ("skipped" if added else "pass"), data["evidence"]
    assert result(data, "same-behaviour") == data["verdict"] == "fail", data["evidence"]


@pytest.mark.parametrize("empty", ["base", "change", None])
def test_only_examples_exercised_on_both_sides_support_a_refactor(empty):
    from factory_cli.verify_examples import _judge_pair

    def outcome(side):
        return {"result": "pass", "code": 0, "output": "1 skipped in 0.01s" if side == empty else "1 passed in 0.01s"}

    item = _judge_pair(".factory/example", "pytest", outcome("base"), outcome("change"), "base", keeps=True)
    assert item["result"] == "skipped"
    assert bool(item.get("passed_both")) == (empty is None)
    if empty:
        assert item["detail"] == f"{empty}: 1 skipped"
