"""The whole suite runs last at every verify and landing, when it is quick (quick_suite.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_first_run import begin, repository, set_up
from test_land import land, record, settled, start
from test_overturned import write

PRICE = "def price(n):\n    return n * {}\n"
OWN = "from price import price\n\n\ndef test_two():\n    assert price(2) == {}\n"
# A test that drives the command line: neither its name nor an import ties it to price.py.
DESK = ("import subprocess\nimport sys\n\n\ndef test_the_desk_prints_a_price():\n"
        "    said = subprocess.run([sys.executable, 'desk.py'], capture_output=True, text=True).stdout\n    assert said == '{}\\n'\n")


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project whose command line is tested by running it, with a run open on it."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE.format(100), "desk.py": "from price import price\n\nprint(price(1))\n", "tests/test_desk.py": DESK.format(100)})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    return project


def suite(cli, project: Path, files: dict[str, str] | None = None) -> tuple[str, str, str]:
    """The verdict, and the result and the detail of the suite's item."""
    write(project, files or {"price.py": PRICE.format(90), "tests/test_price.py": OWN.format(180)})
    code, data = cli(project, "verify", "t1", "--session", "s")[:2]
    assert code == 0, data
    item = next((item for item in data["evidence"] if item["check"] == "suite"), {"result": "", "detail": ""})
    return data["verdict"], item["result"], item["detail"]


def seconds(project: Path, value: int) -> None:
    """The director's own setting, committed before the run looks at it."""
    path = project / ".factory" / "overrides.toml"
    with path.open("a", encoding="utf-8") as overrides:  # set_up left [checks] as the last table
        overrides.write(f"suite_seconds = {value}\n")


def test_a_test_that_nothing_ties_to_the_change_refuses_it(cli, shop: Path):
    verdict, result, detail = suite(cli, shop)
    assert (verdict, result) == ("fail", "fail") and detail.startswith("passes on the base, fails on the change")


def test_a_suite_that_is_green_is_said_to_have_run(cli, shop: Path):
    files = {"price.py": PRICE.format(90), "tests/test_price.py": OWN.format(180), "tests/test_desk.py": DESK.format(90)}
    assert suite(cli, shop, files)[:2] == ("pass", "pass")


def test_a_test_that_was_red_before_is_not_held_against_the_change(cli, tmp_path: Path, shop: Path):
    project = repository(tmp_path / "q", "main")
    write(project, {"price.py": PRICE.format(100), "tests/test_old.py": "def test_old():\n    assert False\n"})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    assert suite(cli, project)[:2] == ("pass", "inconclusive")


def test_a_test_that_fails_now_and_then_is_not_held_against_the_change(cli, tmp_path: Path):
    project, once = repository(tmp_path / "p", "main"), tmp_path / "once"
    flaky = f"from pathlib import Path\n\n\ndef test_now_and_then():\n    seen = Path({str(once)!r})\n    was = seen.exists()\n    seen.touch()\n    assert was\n"
    write(project, {"price.py": PRICE.format(100), "tests/test_flaky.py": flaky})
    set_up(cli, project)
    assert begin(cli, project)[0] == 0
    verdict, result, detail = suite(cli, project)
    assert (verdict, result) == ("pass", "pass") and detail.startswith("passes when run again")


def test_a_slow_suite_is_stopped_said_not_to_have_run_and_left_alone_for_a_day(cli, tmp_path: Path):
    project, log = repository(tmp_path / "p", "main"), tmp_path / "runs.log"
    slow = f"import time\n\n\ndef test_slow():\n    open({str(log)!r}, 'a').write('run ')\n    time.sleep(30)\n"
    write(project, {"price.py": PRICE.format(100), "tests/test_slow.py": slow})
    set_up(cli, project)
    seconds(project, 2)
    git(project, "commit", "-qam", "chore: a short limit")
    assert begin(cli, project)[0] == 0
    verdict, result, detail = suite(cli, project)
    assert (verdict, result) == ("pass", "skipped") and "does not end within 2 s" in detail
    assert suite(cli, project, {"price.py": PRICE.format(80), "tests/test_price.py": OWN.format(160)})[1] == "skipped"
    assert log.read_text(encoding="utf-8").split() == ["run"]


def test_zero_seconds_leaves_the_suite_out(cli, tmp_path: Path):
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": PRICE.format(100), "desk.py": "from price import price\n\nprint(price(1))\n", "tests/test_desk.py": DESK.format(100)})
    set_up(cli, project)
    seconds(project, 0)
    git(project, "commit", "-qam", "chore: no suite")
    assert begin(cli, project)[0] == 0
    assert suite(cli, project)[:2] == ("pass", "")


def test_two_lanes_that_break_each_other_do_not_both_land(cli, project: Path):
    """One lane renames a function and every caller; another, cut before, adds a caller. Each is green alone and git merges them."""
    write(project, {"price.py": "def total(n):\n    return n\n", "conftest.py": "", ".gitignore": "__pycache__/\n.pytest_cache/\n"})
    set_up(cli, project)
    git(project, "switch", "-q", "-c", "dev")
    one, two = start(cli, project, "t1", "grep -q whole price.py"), start(cli, project, "t2", "test -s till.py")
    changes = {"t1": (one, {"price.py": "def whole(n):\n    return n\n", "test_price.py": "from price import whole\n\n\ndef test_it():\n    assert whole(1) == 1\n"}),
               "t2": (two, {"till.py": "from price import total\n\nOWED = total(3)\n", "test_till.py": "import till\n\n\ndef test_till():\n    assert till.OWED == 3\n"})}
    for name, (lane, files) in changes.items():
        write(lane, files)
        code, data = cli(lane, "verify", name, "--session", name)[:2]
        assert (code, data["verdict"]) == (0, "pass"), data
    assert land(cli, one, "t1")[1]["landed"] is True
    code, data = land(cli, two, "t2")
    assert (code, data["landed"]) == (0, False), data
    assert record(project, "t2")["phase"] != "done" and settled(project)
