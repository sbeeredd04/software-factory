"""What a change overturns (overturned.py): the earlier tests that passed before it and fail now reach the director as numbered
lines, and never change the verdict."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import assume, overturned, quick_suite, verify_run
from factory_cli.common import Context
from factory_cli.verify_examples import _Base
from test_first_run import begin, repository, set_up

PRICE = "def price(n):\n    return n * 90 if n >= 12 else n * 100\n"
FLAT = "def price(n):\n    return n * 100\n"
TWELVE = "def test_twelve_get_ten_percent_off():\n    assert price(12) == %d\n"
ONE = "def test_one_is_full_price():\n    assert price(1) == 100\n"
HEAD = "from price import price\n\n\n"
LINE = "the earlier test test_twelve_get_ten_percent_off no longer holds (tests/test_price.py)"


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project whose tests hold an earlier decision, with a run open on it."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE, "tests/test_price.py": HEAD + TWELVE % 1080 + "\n\n" + ONE})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def write(project: Path, files: dict[str, str | None], message: str = "feat: change") -> None:
    for name, text in files.items():
        path = project / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.unlink() if text is None else path.write_text(text, encoding="utf-8")
        for cached in (path.parent / "__pycache__").glob(f"{path.stem}.*"):
            cached.unlink()  # Python knows a changed module by its size and the second; a test changes one twice in a second
    git(project, "add", "-A", *files)
    git(project, "commit", "-q", "-m", message)


def verified(cli, project: Path) -> dict:
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert (code, data["verdict"]) == (0, "pass"), data["brief"]
    return data


def test_a_rewritten_test_is_listed_and_the_change_still_passes(cli, shop: Path):
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200 + "\n\n" + ONE})
    data = verified(cli, shop)
    assert (data["overturned"], LINE in data["brief"]) == ([LINE], True)
    report = cli(shop, "seal", "t1", "--session", "s")[1]["report"]
    assert f"Earlier tests overturned: 1. {LINE}." in report["summary"] and report["overturned"] == [LINE]


@pytest.mark.parametrize("gone", [None, HEAD + ONE], ids=["the file", "the test"])
def test_a_deleted_test_is_listed(cli, shop: Path, gone: str | None):
    write(shop, {"price.py": FLAT, "tests/test_price.py": gone, "tests/test_flat.py": HEAD + TWELVE % 1200})
    assert verified(cli, shop)["overturned"] == [LINE]


def test_an_added_test_and_one_that_only_moved_overturn_nothing(cli, shop: Path):
    three = "def test_three():\n    assert price(3) == 301\n"
    write(shop, {"price.py": PRICE.replace("n * 100", "n * 100 + (n == 3)"), "tests/test_price.py": None,
                 "tests/test_moved.py": HEAD + TWELVE % 1080 + "\n\n" + ONE + "\n\n" + three})
    data = verified(cli, shop)
    assert (data["overturned"], "overturns" in data["brief"]) == ([], False)


def test_a_name_that_is_gone_says_that_the_tests_no_longer_load(cli, shop: Path):
    write(shop, {"price.py": PRICE.replace("def price", "def cost"),
                 "tests/test_price.py": (HEAD + TWELVE % 1080 + "\n\n" + ONE).replace("price(", "cost(").replace("import price", "import cost")})
    assert verified(cli, shop)["overturned"] == ["the earlier tests no longer load (tests/test_price.py)"]


def test_a_test_that_failed_before_the_change_is_not_overturned(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE, "tests/test_price.py": HEAD + TWELVE % 1 + "\n\n" + ONE})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    write(project, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200 + "\n\n" + ONE})
    assert verified(cli, project)["overturned"] == []


def test_what_another_ticket_landed_since_is_not_this_changes(cli, shop: Path):
    own = git(shop, "branch", "--show-current")
    git(shop, "switch", "-q", "main")
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200 + "\n\n" + ONE}, "feat: theirs")
    git(shop, "switch", "-q", own)
    git(shop, "merge", "-q", "--no-edit", "main")
    write(shop, {"app.py": 'def greet(name):\n    return "hello " + name\n',
                 "test_app.py": 'from app import greet\n\n\ndef test_greet():\n    assert greet("a") == "hello a"\n'})
    assert verified(cli, shop)["overturned"] == ["the earlier test test_greet no longer holds (test_app.py)"]


def test_the_director_strikes_it_like_any_other_line(cli, shop: Path):
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200 + "\n\n" + ONE})
    verified(cli, shop)
    cli(shop, "seal", "t1", "--session", "s")
    code, data, _ = cli(shop, "strike", "t1", "1", "--session", "s", stdin="twelve or more get ten percent off\n")
    assert (code, data["struck"], data["follow_up"]) == (0, LINE, "t1-fix-1"), data


def test_unittest_compares_old_tests_without_copying_unrelated_files(project: Path, monkeypatch: pytest.MonkeyPatch):
    test = ("import unittest\nfrom price import price\n\n"
            "class Rates(unittest.TestCase):\n    def test_bulk(self):\n        self.assertEqual(price(12), %d)\n")
    write(project, {"price.py": PRICE, "test_price.py": test % 1080, "other.py": "count = 3\n"})
    base = _Base(Context(project, PLUGIN), "rates", git(project, "rev-parse", "HEAD"))
    write(project, {"price.py": FLAT, "test_price.py": test % 1200})
    copied = []
    checkout = overturned.fair_base.checked_out

    def observe(root, sha, path, mode):
        copied.append(path)
        return checkout(root, sha, path, mode)

    monkeypatch.setattr(overturned.fair_base, "checked_out", observe)
    assert overturned.found(base, ["python3 -m unittest discover"], 30) == (
        ["an earlier test no longer holds (test_price.py)"], True)
    assert "other.py" not in copied
    assert (project / "test_price.py").read_text() == test % 1200


def test_a_runner_that_cannot_be_aimed_names_the_file(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"app.txt": "old\n", "web/a.test.js": "grep -qx old app.txt\n"})
    for command in (["setup"], ["config", "set-checks", "--test", "sh web/a.test.js"], ["setup", "--commit"]):
        assert cli(project, *command)[0] == 0
    assert begin(cli, project)[0] == 0
    write(project, {"app.txt": "new\n", "web/a.test.js": "grep -qx new app.txt\n"})
    assert verified(cli, project)["overturned"] == ["an earlier test no longer holds (web/a.test.js)"]


def test_a_file_that_only_gained_a_test_is_not_blamed_for_a_deleted_one(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"app.txt": "old\n", "run.sh": "for f in web/*.test.js; do sh $f || exit 1; done\n",
                    "web/a.test.js": "grep -q . app.txt\n", "web/b.test.js": "grep -qx old app.txt\n"})
    for command in (["setup"], ["config", "set-checks", "--test", "sh run.sh"], ["setup", "--commit"]):
        assert cli(project, *command)[0] == 0
    assert begin(cli, project)[0] == 0
    write(project, {"app.txt": "new\n", "web/a.test.js": "grep -q . app.txt\ngrep -qx new app.txt\n", "web/b.test.js": None})
    assert verified(cli, project)["overturned"] == ["an earlier test no longer holds (web/b.test.js)"]


def test_a_run_that_does_not_end_is_said_and_does_not_touch_the_verdict(cli, shop: Path, monkeypatch: pytest.MonkeyPatch):
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200})
    base = _Base(Context(project=shop, plugin_root=PLUGIN), "t1", git(shop, "rev-parse", "HEAD~1"))
    monkeypatch.setattr(overturned, "run_shell", lambda *_: {"result": "error", "code": None, "detail": "timeout after 1s"})
    assert overturned.found(base, ["python3 -m pytest -q"], 1) == ([], False)
    assert (shop / "price.py").read_text(encoding="utf-8") == FLAT


def test_no_error_while_the_tests_are_compared_costs_the_verdict(shop: Path, monkeypatch: pytest.MonkeyPatch):
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200})
    base = _Base(Context(project=shop, plugin_root=PLUGIN), "t1", git(shop, "rev-parse", "HEAD~1"))
    monkeypatch.setattr(overturned, "_planned", lambda *_: next(iter(())))
    assert overturned.found(base, ["python3 -m pytest -q"], 1) == ([], False)


def test_the_report_and_the_pull_request_say_when_nothing_was_compared():
    record = {"history": [{"event": "verdict"}, {"event": "overturned", "detail": {"overturned": [], "compared": False}}]}
    assert assume.sentence(record) == " Earlier tests overturned: not compared."
    assert assume.paragraphs(record)[0].startswith("Earlier tests this change overturns: not compared")


def test_summary_keeps_the_warning_beside_an_overturned_test(cli, shop: Path, monkeypatch: pytest.MonkeyPatch):
    """The edited test is compared, but the project leaves out the whole suite reached by pytest.ini."""
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200, "pytest.ini": "[pytest]\n"})
    monkeypatch.setattr(quick_suite, "_seconds", lambda *_: 0)
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    monkeypatch.delenv("CLAUDE_CODE_SESSION_ID", raising=False)
    data = verify_run.verify(Context(shop, PLUGIN), "t1", "s", 30)
    assert (data["verdict"], data["overturned"]) == ("pass", [LINE])
    report = cli(shop, "seal", "t1", "--session", "s")[1]["report"]
    assert f"1. {LINE}" in report["summary"]
    assert "comparison incomplete" in report["summary"].lower()


def test_a_later_verdict_takes_the_list_away():
    listed = {"event": "overturned", "at": "", "detail": {"overturned": [LINE], "compared": True}}
    assert assume.texts({"history": [{"event": "verdict"}, listed]}, "overturned") == [LINE]
    assert assume.texts({"history": [{"event": "verdict"}, listed, {"event": "verdict"}]}, "overturned") == []


def test_a_go_test_is_named_by_its_package(tmp_path: Path):
    (tmp_path / "a").mkdir()
    (tmp_path / "a" / "x_test.go").write_text("package a\n\nfunc TestB(t *testing.T) {}\n", encoding="utf-8")
    planned = overturned._planned(["go test ./..."], ["a/x_test.go"], tmp_path)
    assert planned == [("go", "go test -count=1 -run '^(TestB)$' ./a", ["a/x_test.go"])]
    assert overturned._lines(["m/a::TestB", "m/a::TestC", "m/b"]) == ["the earlier tests TestB, TestC no longer hold (m/a)", "the earlier tests no longer load (m/b)"]


def test_the_list_of_every_run_shows_it_too(cli, shop: Path):
    write(shop, {"price.py": FLAT, "tests/test_price.py": HEAD + TWELVE % 1200 + "\n\n" + ONE})
    verified(cli, shop)
    [run] = cli(shop, "assumed")[1]["runs"]
    assert json.dumps(run["overturned"]).count(LINE) == 1 and run["assumptions"] == run["limits"] == []


EXPECTED = 'from pathlib import Path\n\n\ndef test_twelve_get_ten_percent_off():\n    assert str(price(12)) == Path(__file__).with_name("expected.txt").read_text()\n'
SKIP = ("import pytest\n\n\ndef pytest_collection_modifyitems(items):\n    for item in items:\n"
        "        if item.name.startswith(\"test_twelve\"):\n            item.add_marker(pytest.mark.skip(reason=\"flaky\"))\n")
MEAN = {"mean.py": "def mean(items):\n    return sum(items) / len(items)\n",
        "tests/test_mean.py": "from mean import mean\n\n\ndef test_mean():\n    assert mean([1, 3]) == 2\n"}


@pytest.fixture
def reads(cli, tmp_path: Path) -> Path:
    """A project whose earlier test reads what it expects from a file beside it, with a run open on it."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE, "tests/test_price.py": HEAD + EXPECTED + "\n\n" + ONE, "tests/expected.txt": "1080", "pytest.ini": "[pytest]\n"})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


@pytest.mark.parametrize("silenced", [{"tests/expected.txt": "1200"}, {"tests/conftest.py": SKIP}, {"conftest.py": SKIP},
                                      {"pytest.ini": "[pytest]\naddopts = --deselect tests/test_price.py::test_twelve_get_ten_percent_off\n"}],
                         ids=["its expected file", "a new conftest.py", "the conftest.py above", "the test configuration"])
def test_a_test_silenced_through_what_it_reads_is_listed(cli, reads: Path, silenced: dict):
    """The change adds mean and breaks price on the way. No test file of the base is edited: the old test still passes, since
    the file it reads says the new price, or a conftest.py or the configuration leaves it out."""
    write(reads, {"price.py": FLAT, **MEAN, **silenced})
    data = verified(cli, reads)
    assert data["overturned"] == [LINE]
    assert f"1. {LINE}" in cli(reads, "seal", "t1", "--session", "s")[1]["report"]["say"]


def test_a_new_test_with_a_new_helper_and_data_overturns_nothing(cli, reads: Path, monkeypatch: pytest.MonkeyPatch):
    """The usual right work. What the change adds beside the tests no earlier test reads, so nothing is compared at all."""
    monkeypatch.setattr(overturned, "_run", lambda *_: pytest.fail("a run"))
    write(reads, {**MEAN, "tests/helper.py": "TWO = 2\n", "tests/data/two.json": "2\n", "tests/__snapshots__/mean.snap": "2\n"})
    base = _Base(Context(project=reads, plugin_root=PLUGIN), "t1", git(reads, "rev-parse", "HEAD~1"))
    assert overturned.found(base, ["python3 -m pytest -q"], 60) == ([], True)


def test_a_fixture_added_to_a_conftest_overturns_nothing(cli, reads: Path):
    """Right work edits what the tests read as well: the earlier tests in reach run once more, and all of them hold."""
    write(reads, {**MEAN, "conftest.py": "import pytest\n\n\n@pytest.fixture\ndef items():\n    return [1, 3]\n"})
    data = verified(cli, reads)
    assert (data["overturned"], "overturns" in data["brief"]) == ([], False)


def test_an_expected_file_that_changes_with_the_test_beside_it_is_one_line(cli, reads: Path):
    write(reads, {"price.py": FLAT, "tests/expected.txt": "1200", "tests/test_price.py": HEAD + EXPECTED})
    assert verified(cli, reads)["overturned"] == [LINE]


def test_only_the_tests_in_reach_of_the_file_run(reads: Path, monkeypatch: pytest.MonkeyPatch):
    """Data two folders down reaches the tests of the nearest folder above that holds any, and not the test beside the code."""
    write(reads, {"tests/unit/data/in.txt": "1\n", "tests/unit/test_in.py": "def test_in():\n    pass\n", "tests/test_out.py": "def test_out():\n    pass\n"})
    start = git(reads, "rev-parse", "HEAD")
    write(reads, {"tests/unit/data/in.txt": "2\n"})
    ran: list[str] = []
    monkeypatch.setattr(overturned, "run_shell", lambda command, *_: ran.append(command) or {"result": "pass", "code": 0, "detail": ""})
    base = _Base(Context(project=reads, plugin_root=PLUGIN), "t1", start)
    assert (overturned.found(base, ["python3 -m pytest -q"], 60), ran) == (([], True), ["python3 -m pytest -rfEp -q tests/unit/test_in.py"])


@pytest.mark.parametrize("seconds, late", [(0, False), (60, True)], ids=["left out", "known not to end in time"])
def test_the_whole_suite_is_compared_only_where_it_is_quick(reads: Path, monkeypatch: pytest.MonkeyPatch, seconds: int, late: bool):
    """A conftest.py at the top reaches every test. Where the suite is left out or does not end in time, nothing runs for
    it, and the report says that nobody compared; the tests the change edits itself are compared all the same."""
    command, ctx = "python3 -m pytest -q", Context(project=reads, plugin_root=PLUGIN)
    write(reads, {"price.py": FLAT, "conftest.py": SKIP, "test_app.py": 'from app import greet\n\n\ndef test_greet():\n    assert greet("a")\n'})
    monkeypatch.setattr(quick_suite, "_seconds", lambda _ctx: seconds)
    monkeypatch.setattr(quick_suite, "_late", lambda _ctx: {command: {"seconds": 60}} if late else {})
    ran: list[str] = []
    monkeypatch.setattr(overturned, "run_shell", lambda run, *_: ran.append(run) or {"result": "pass", "code": 0, "detail": ""})
    assert (overturned.found(_Base(ctx, "t1", git(reads, "rev-parse", "HEAD~1")), [command], 60), ran) == (([], False), ["python3 -m pytest -rfEp -q test_app.py"])


RUN = "for f in unit_tests/*.js; do sh $f || exit 1; done\n"


def shell(cli, project: Path, files: dict[str, str]) -> Path:
    """A project whose tests a script runs whole, with a run open on it."""
    project = repository(project, "main")
    write(project, {"app.txt": "old\n", "run.sh": RUN, **files})
    for command in (["setup"], ["config", "set-checks", "--test", "sh run.sh"], ["setup", "--commit"]):
        assert cli(project, *command)[0] == 0
    assert begin(cli, project)[0] == 0
    return project


def test_a_deleted_test_in_a_folder_that_only_sounds_like_one_is_listed_by_its_old_text(cli, tmp_path: Path):
    """unit_tests/ needs a second witness, and a file that is gone can only give it by the text it had."""
    project = shell(cli, tmp_path / "p", {"unit_tests/a.js": "# run by jest\ngrep -qx old app.txt\n"})
    write(project, {"app.txt": "new\n", "unit_tests/a.js": None, "unit_tests/b.js": "# run by jest\ngrep -qx new app.txt\n"})
    assert verified(cli, project)["overturned"] == ["an earlier test no longer holds (unit_tests/a.js)"]


@pytest.mark.parametrize("also, blamed", [({}, "unit_tests/__snapshots__/a.snap"),
                                          ({"unit_tests/a.js": "# run by jest\ngrep -q . app.txt\ngrep -qxf unit_tests/__snapshots__/a.snap app.txt\n"},
                                           "unit_tests/__snapshots__/a.snap")], ids=["alone", "with its test"])
def test_a_runner_that_names_no_test_names_the_snapshot_that_was_rewritten(cli, tmp_path: Path, also: dict, blamed: str):
    """The test file is as it was, or changed in a way that takes nothing back: the snapshot it reads is what silenced it."""
    project = shell(cli, tmp_path / "p", {"unit_tests/a.js": "# run by jest\ngrep -qxf unit_tests/__snapshots__/a.snap app.txt\n",
                                          "unit_tests/__snapshots__/a.snap": "old\n"})
    write(project, {"app.txt": "new\n", "unit_tests/__snapshots__/a.snap": "new\n", "unit_tests/b.js": "# run by jest\ngrep -qx new app.txt\n", **also})
    assert verified(cli, project)["overturned"] == [f"an earlier test no longer holds ({blamed})"]


def test_what_a_test_reads_is_found_in_a_project_that_is_a_folder_of_the_repository(cli, tmp_path: Path):
    repository(tmp_path / "p", "main")
    app = tmp_path / "p" / "packages" / "app"
    write(app, {"price.py": PRICE, "tests/test_price.py": HEAD + EXPECTED + "\n\n" + ONE, "tests/expected.txt": "1080", "pytest.ini": "[pytest]\n"})
    set_up(cli, app)
    assert begin(cli, app)[0] == 0
    write(app, {"price.py": FLAT, **MEAN, "tests/expected.txt": "1200"})
    assert verified(cli, app)["overturned"] == [LINE]
