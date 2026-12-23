"""What a change overturns (overturned.py): the earlier tests that passed before it and fail now reach the director as numbered
lines, and never change the verdict."""

from __future__ import annotations

import json
from pathlib import Path

import pytest
from conftest import PLUGIN, git
from factory_cli import assume, overturned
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
