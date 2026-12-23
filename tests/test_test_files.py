"""Which file is a test (facts.is_test), and which one belongs to the tests and stays on the base side (fair_base.testish)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git, run_cli
from factory_cli import facts, fair_base, overturned, verify_run
from test_overturned import write


@pytest.mark.parametrize("path", [
    "tests/test_size.py", "size_test.py", "shop/tests.py", "test.py", "tests/test_gr\N{LATIN SMALL LETTER O WITH DIAERESIS}\N{LATIN SMALL LETTER SHARP S}e.py",
    "a/x_test.go",
    "test/calc.js", "test/deep/calc.mjs", "web/calc.test.mjs", "web/calc-test.cjs", "web/calc_test.ts", "web/test-calc.js", "web/test.ts",
    "web/Calc.spec.tsx", "src/__tests__/Calc.jsx", "tests/calc.js", "spec/calcSpec.js",
    "tests/calc.rs", "src/calc/tests.rs", "spec/calc_spec.rb", "test/models/calc_test.rb",
    "src/test/java/shop/PriceTest.java", "Shop.Tests/PriceTests.cs", "Tests/ShopTests/PriceTests.swift", "tests/Unit/PriceTest.php",
    "tests/run.sh", "test/calc.bats", "test/calc_test.exs",
    "src/androidTest/java/PriceTest.java", "ShopTests/PriceTests.swift", "src/commonTest/kotlin/PriceSpec.kt", "unit_tests/calc.js"])
def test_a_file_that_a_runner_collects_is_a_test(path: str):
    assert facts.is_test(path) and fair_base.testish(path)


@pytest.mark.parametrize("path", [
    "conftest.py", "tests/conftest.py", "tests/helper.py", "tests/__init__.py", "tests/testing/fake.py", "tests/data.json",
    "test/calc.test.js.snap", "spec/support/db.rb", "a/testdata/in.go", "src/__mocks__/clock.ts", "app/fixtures/users.json",
    "tests/fixtures/users.py", "spec/fixtures/users.json"])
def test_a_helper_or_fixture_of_the_tests_is_none_and_stays_with_them(path: str):
    """Put back on the base side, it would make the new test red for want of its helper: a pass that nothing shows."""
    assert not facts.is_test(path) and fair_base.testish(path)


@pytest.mark.parametrize("path", [
    "src/accept-invite.js", "lib/reject-reason.ts", "app/fixtures/schedule.py", "fixtures/index.ts", "latest.py", "src/contest.js",
    "web/ABTest.tsx", "src/Latest.java", "price.go", "tests.go", "docs/test.md", "README.md",
    "src/JobSpec.kt", "src/main/java/HotelSuite.java", "api/PodSpec.java", "Office/OfficeSuite.cs", "Sources/TestFlightClient.swift",
    "src/ABTest.java", "spec/JobSpec.kt", "app/testing/schedule.py", "testing/fake.py", "spec/openapi.yaml", "contest/a.js"])
def test_a_product_file_whose_name_only_looks_like_one_is_none(path: str):
    """A class called JobSpec or HotelSuite, and a folder called testing or spec, are product as often as not."""
    assert not facts.is_test(path) and not fair_base.testish(path)


JUNIT = "import org.junit.jupiter.api.Test;\n\nclass PriceTest {\n    @Test\n    void holds() {}\n}\n"


@pytest.mark.parametrize("path, text, test, kept", [
    ("PriceTest.java", JUNIT, True, True),  # beside the code, as in a kata
    ("PriceTest.java", "class PriceTest {\n    int price() { return 1; }\n}\n", False, False),
    ("spec/PriceSpec.php", "<?php\nuse PhpSpec\\ObjectBehavior;\n", True, True),
    ("testing/fake.py", "import pytest\n\n\n@pytest.fixture\ndef clock():\n    return 0\n", False, True),
    ("app/testing/schedule.py", "def due(days):\n    return days > 30\n", False, False)])
def test_a_name_that_only_sounds_like_a_test_counts_when_the_file_names_a_test_framework(tmp_path: Path, path: str, text: str, test: bool, kept: bool):
    """The second witness for a class name or a folder that product code has too, where no test folder holds the file."""
    (tmp_path / path).parent.mkdir(parents=True, exist_ok=True)
    (tmp_path / path).write_text(text)
    assert (facts.is_test(path, tmp_path), fair_base.testish(path, tmp_path)) == (test, kept)


def opened(project: Path, command: str, files: dict[str, str], kind: str | None = None) -> Path:
    """A project with these files and this test command, and a run open on it."""
    write(project, files)
    for args in (("setup",), ("config", "set-checks", "--test", command), ("setup", "--commit")):
        code, data, _ = run_cli(project, *args)
        assert code == 0, data
    if kind:
        write(project, {".factory/tickets/t1/ticket.md": f"---\nkind: {kind}\n---\n\nIt must say new.\n"})
    code, data, _ = run_cli(project, "begin", "t1", "--session", "s", "--ask", "say new")
    assert code == 0, data
    return project


def verified(project: Path) -> dict:
    code, data, _ = run_cli(project, "verify", "t1", "--session", "s", "--timeout", "60")
    assert code == 0, data
    return data


OLD, NEW = "grep -qx old %s\n", "grep -qx new %s\n"


@pytest.mark.parametrize("product", ["src/accept-invite.txt", "app/fixtures/schedule.py", "src/JobSpec.kt", "app/testing/schedule.py",
                                     "src/main/java/HotelSuite.java"])
def test_a_product_file_with_the_name_of_a_test_is_put_back_like_any_other(project: Path, product: str):
    """It stayed at the change on the base side, so the right test passed there and right work was refused."""
    opened(project, "sh test/say.js", {product: "old\n", "test/say.js": OLD % product})
    write(project, {product: "new\n", "test/say.js": NEW % product})
    data = verified(project)
    assert (data["verdict"], [e["result"] for e in data["evidence"] if e["check"] == "change-test"]) == ("pass", ["pass"]), data["evidence"]


@pytest.mark.parametrize("name", ["test_gr\N{LATIN SMALL LETTER O WITH DIAERESIS}\N{LATIN SMALL LETTER SHARP S}e.py", "test_a b.py", 'test_"a".py'])
def test_a_changed_test_is_found_whatever_letters_its_name_holds(project: Path, name: str):
    """git quotes such a name in a list of lines, and a quoted name ends like no test."""
    start = git(project, "rev-parse", "HEAD")
    write(project, {f"tests/{name}": "def test_a():\n    pass\n"})
    assert verify_run._change_tests(project, start) == verify_run._commit_files(project, "HEAD") == [f"tests/{name}"]
    added = git(project, "rev-parse", "HEAD")
    write(project, {f"tests/{name}": None})
    assert (verify_run._change_tests(project, added), overturned._changed_tests(project, added)) == ([], [f"tests/{name}"])


SIZE = "def size(n):\n    return n * %d\n"
TWICE = "from size import size\n\n\ndef test_size():\n    assert size(2) == %d\n"


def test_a_project_in_a_folder_of_the_repository_is_verified_like_any_other(project: Path):
    """git names a file from the top of the repository: the base side put nothing back, and pytest found no such file."""
    write(project, {"lib/other.py": "OTHER = 1\n"})
    app = opened(project / "packages" / "app", "python3 -m pytest -q", {"size.py": SIZE % 2, "tests/test_size.py": TWICE % 4})
    write(app, {"size.py": SIZE % 3, "tests/test_size.py": TWICE % 6})
    data = verified(app)
    changed = [(e["command"], e["result"], e["detail"]) for e in data["evidence"] if e["check"] == "change-test"]
    assert changed == [("python3 -m pytest -q tests/test_size.py", "pass", "base exit 1; change exit 0")], data["evidence"]
    assert (data["verdict"], data["overturned"]) == ("pass", ["the earlier test test_size no longer holds (tests/test_size.py)"])


def test_a_new_helper_and_a_test_about_nothing_else_do_not_pass(project: Path):
    opened(project, "python3 -m pytest -q", {"app.py": "VALUE = 1\n"})
    write(project, {"tests/helper.py": "TWO = 2\n", "tests/test_two.py": "from helper import TWO\n\n\ndef test_two():\n    assert TWO == 2\n"})
    assert verified(project)["verdict"] == "fail"


def test_a_reproduction_may_have_any_name_of_a_test_and_the_ticket_beside_it(project: Path):
    opened(project, "sh src/say.test.mjs", {"src/say.txt": "old\n", "src/say.test.mjs": "true\n"}, kind="bug")
    write(project, {"src/say.test.mjs": NEW % "src/say.txt", ".factory/tickets/t1/notes.md": "seen\n"}, "test(say): reproduce t1")
    write(project, {"src/say.txt": "new\n"}, "fix(say): say new")
    data = verified(project)
    assert (data["verdict"], [e["result"] for e in data["evidence"] if e["check"] == "bug-repro"]) == ("pass", ["pass"]), data["evidence"]


def test_a_reproduction_that_holds_the_fix_is_still_refused(project: Path):
    opened(project, "sh src/say.test.mjs", {"src/say.txt": "old\n", "src/say.test.mjs": "true\n"}, kind="bug")
    write(project, {"src/say.test.mjs": NEW % "src/say.txt", "src/say.txt": "new\n"}, "test(say): reproduce t1")
    assert "reproduction commit changes non-test files: src/say.txt" in [e["detail"] for e in verified(project)["evidence"]]
