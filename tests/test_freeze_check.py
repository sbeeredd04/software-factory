"""factory freeze runs each example once, before nobody can edit it any more, and locks nothing that verify could never pass."""

from __future__ import annotations

from pathlib import Path

import pytest
from test_first_run import repository, set_up
from test_overturned import write

HERE = ".factory/tickets/t1/examples"
RED = "# run: test -f shipped.txt\n"


@pytest.fixture
def shop(cli, tmp_path: Path) -> Path:
    """A project with a price and a ticket whose examples are still a draft."""
    project = repository(tmp_path / "p", "main")
    write(project, {"price.py": "def price(n):\n    return n * 100\n", "tests/test_price.py": "def test_one():\n    pass\n"})
    set_up(cli, project)
    return project


def draft(project: Path, cases: dict[str, str], kind: str = "feature") -> None:
    write(project, {f"{HERE}/{name}": text for name, text in {"NO_REJECT.md": "Nothing is refused.\n", **cases}.items()})
    write(project, {".factory/tickets/t1/ticket.md": f"---\nkind: {kind}\n---\n\nShip it.\n"})


def refusal(cli, project: Path) -> str:
    code, data = cli(project, "freeze", "t1")[:2]
    assert (code, (data.get("error") or {}).get("code")) == (1, "unusable_example"), data
    assert not (project / ".factory/tickets/t1/examples.lock").exists()
    return data["error"]["message"]


@pytest.mark.parametrize("name, text, why", [
    ("accept-a.md", "Given a, expect b.\n", "names no command"),
    ("accept-a.test.js", '// run: {\n  "value": [\n', "is no shell command"),
    ("accept-a.py", "# run: no-such-runner a.py\n", "cannot run here"),
    ("accept-a.py", f"# run: python3 {HERE}/accept-a.py\nassert (1 ==\n", "does not parse"),
    ("accept-a.sh", f"# run: sh {HERE}/accept-a.sh\nif true; then (\n", "does not parse"),
    ("accept-a.py", f"# run: python3 -m pytest -q {HERE}/accept-a.py\nVALUE = 1\n", "holds no test"),
    ("accept-a.py", "# run: test -f price.py\n", "passes without the change"),
], ids=["prose", "a torn run line", "a missing program", "broken python", "broken shell", "no test in it", "passes already"])
def test_an_example_that_could_never_pass_verify_is_not_frozen(cli, shop: Path, name: str, text: str, why: str):
    draft(shop, {name: text, "accept-good.sh": RED})
    said = refusal(cli, shop)
    assert f"{name} {why}" in said and "accept-good.sh" not in said


def test_a_product_module_that_does_not_parse_is_not_blamed_on_the_example(cli, shop: Path):
    write(shop, {"till.py": "def (\n"})
    draft(shop, {"accept-a.py": f"# run: python3 {HERE}/accept-a.py\nimport sys\nsys.path.insert(0, '.')\nimport till\n"})
    assert cli(shop, "freeze", "t1")[0] == 0


def test_freeze_says_how_each_example_fails_today(cli, shop: Path):
    draft(shop, {"accept-a.py": f"# run: python3 {HERE}/accept-a.py\nraise SystemExit('nothing is shipped yet')\n"})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert (code, data["fails_today"]) == (0, {"examples/accept-a.py": "exit 1: nothing is shipped yet"})


def test_code_written_before_the_example_does_not_count_as_passing_already(cli, shop: Path):
    draft(shop, {"accept-a.sh": RED})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    write(shop, {"shipped.txt": "yes\n"})
    assert cli(shop, "freeze", "t1")[0] == 0
    assert (shop / "shipped.txt").read_text() == "yes\n"


def test_a_slip_can_be_corrected_until_the_run_changes_the_code(cli, shop: Path):
    draft(shop, {"accept-a.sh": "# run: test -f shiped.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "freeze", "t1", "--undo")[:2] == (0, {"ticket": "t1", "frozen": False})
    (shop / HERE / "accept-a.sh").write_text(RED)
    assert cli(shop, "freeze", "t1")[0] == 0
    write(shop, {"shipped.txt": "yes\n"})
    code, data = cli(shop, "freeze", "t1", "--undo")[:2]
    assert (code, data["error"]["code"]) == (1, "already_frozen") and "shipped.txt" in data["error"]["message"]
    assert cli(shop, "verify-lock", "t1")[1]["ok"]


def test_a_refactoring_is_held_by_an_example_that_passes_before_and_after(cli, shop: Path):
    draft(shop, {"accept-same.py": "# run: python3 -c 'import price; assert price.price(1) == 100'\n"}, "refactor")
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    write(shop, {"price.py": "UNIT = 90\n\n\ndef price(n):\n    return n * UNIT\n"})
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "fail"
    write(shop, {"price.py": "UNIT = 100\n\n\ndef price(n):\n    return n * UNIT\n"})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["brief"]
    summary = cli(shop, "seal", "t1", "--session", "s")[1]["report"]["summary"]
    assert "Said to keep the behaviour: 1. nobody notices a difference" in summary
