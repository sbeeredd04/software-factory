"""factory freeze runs each example once, before nobody can edit it any more, and locks nothing that verify could never pass."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from conftest import git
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


def test_an_example_that_writes_beside_itself_is_not_frozen(cli, shop: Path):
    """An output file in examples/ would be locked with them, and verify's own run of the example changes it."""
    body = f"# run: sh {HERE}/accept-a.sh\ndate > {HERE}/out.txt\necho more >> {HERE}/lib.txt\ntest -f shipped.txt\n"
    draft(shop, {"accept-a.sh": body, "lib.txt": "one\n"})
    for _again in range(2):  # what the first trial run wrote is gone, so the second finds it as well
        said = refusal(cli, shop)
        assert "accept-a.sh writes examples/lib.txt, examples/out.txt into the examples" in said
        assert not (shop / HERE / "out.txt").exists() and (shop / HERE / "lib.txt").read_text() == "one\n"


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
IMPORTS = (f"// run: node --test {HERE}/accept-a.test.mjs\nimport test from 'node:test'\n"
           "import {{ {} }} from '../../../../price.mjs'\ntest('a dozen', () => {})\n")


@pytest.mark.parametrize("name, text", [
    ("accept-a.sh", "# run: sh scripts/release.sh --dry-run\n"),
    ("accept-a.sh", f"# run: sh {HERE}/accept-a.sh\n./bin/release --dry-run\n"),
    ("accept-a.py", f"# run: python3 {HERE}/accept-a.py\nimport json\ncompile('{{', 'said by the product', 'eval')\n"),
    pytest.param("accept-a.test.mjs", IMPORTS.format("dozen", "dozen()"), marks=NODE),
    pytest.param("accept-a.test.mjs", IMPORTS.format("price", "JSON.parse('Name: shop')"), marks=NODE),
], ids=["a script to come", "a program to come", "a syntax error at run time", "an export to come", "JSON to come"])
def test_an_example_that_fails_only_for_what_the_change_will_add_is_frozen(cli, shop: Path, name: str, text: str):
    """Missing behaviour is what an example is for. Only the file's own parser says that it does not parse."""
    write(shop, {"price.mjs": "export const price = (n) => n * 100\n", "package.json": '{"type": "module"}\n'})
    draft(shop, {name: text})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0 and data["fails_today"][f"examples/{name}"].startswith("exit "), data


def test_a_product_module_that_does_not_parse_is_not_blamed_on_the_example(cli, shop: Path):
    write(shop, {"till.py": "def (\n"})
    draft(shop, {"accept-a.py": f"# run: python3 {HERE}/accept-a.py\nimport sys\nsys.path.insert(0, '.')\nimport till\n"})
    assert cli(shop, "freeze", "t1")[0] == 0


def test_what_the_trial_run_writes_into_the_project_is_no_part_of_the_change(cli, shop: Path):
    """The trial run is a test run of the kernel's own, as verify's are: a file it changes goes back, and one it makes
    is in no patch. Else what the code without the change printed counts as the agent's work, and seal asks for a
    commit of it."""
    write(shop, {"settings.ini": "mode = live\n"})
    draft(shop, {"accept-a.sh": f"# run: sh {HERE}/accept-a.sh\necho trial > settings.ini\ndate > prices.csv\ntest -f shipped.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert (shop / "settings.ini").read_text() == "mode = live\n" and (shop / "prices.csv").is_file()
    write(shop, {"shipped.txt": "yes\n"})
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "pass"
    assert cli(shop, "seal", "t1", "--session", "s")[0] == 0


def test_a_trial_run_is_watched_in_a_repository_with_no_commit_yet(cli, tmp_path: Path):
    """A project that begins empty has no commit to compare with. Every file is new there, and one that the trial run
    changed goes back all the same."""
    project = repository(tmp_path / "p", "main", commit=False)
    assert cli(project, "setup")[0] == 0
    (project / HERE).mkdir(parents=True)
    for name, text in {f"{HERE}/NO_REJECT.md": "Nothing is refused.\n", ".factory/tickets/t1/ticket.md": "---\nkind: feature\n---\n\nShip it.\n",
                       f"{HERE}/accept-a.sh": f"# run: sh {HERE}/accept-a.sh\necho trial > app.py\ntest -f shipped.txt\n"}.items():
        (project / name).write_text(text)
    code, data = cli(project, "freeze", "t1")[:2]
    assert code == 0 and "greet" in (project / "app.py").read_text(), data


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
    git(shop, "switch", "-q", "main")  # the run is asked, not the files that are checked out
    code, data = cli(shop, "freeze", "t1", "--undo")[:2]
    assert (code, data["error"]["code"]) == (1, "already_frozen") and "shipped.txt" in data["error"]["message"]
    assert cli(shop, "verify-lock", "t1")[1]["ok"]


def test_a_file_that_the_run_did_not_commit_keeps_no_slip_locked(cli, shop: Path):
    """Notes of the director, a cache or what the trial run wrote are no code of the run. The undo stays on the run."""
    (shop / "notes.txt").write_text("call the supplier\n")
    draft(shop, {"accept-a.sh": "# run: test -f shiped.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "freeze", "t1", "--undo")[:2] == (0, {"ticket": "t1", "frozen": False})
    last = cli(shop, "run", "show", "t1")[1]["history"][-1]
    assert (last["event"], list(last["detail"]["files"])) == ("unfrozen", ["examples/NO_REJECT.md", "examples/accept-a.sh"])


def test_examples_that_have_failed_the_code_stay_locked_on_every_branch(cli, shop: Path):
    """After a verdict the examples have judged the run. Another branch, where the code is not, unlocks nothing."""
    draft(shop, {"accept-a.sh": "# run: grep -q yes shipped.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    (shop / "shipped.txt").write_text("no\n")
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "fail"
    (shop / "shipped.txt").unlink()
    git(shop, "switch", "-q", "main")
    code, data = cli(shop, "freeze", "t1", "--undo")[:2]
    assert (code, data["error"]["code"]) == (1, "already_frozen"), data


def test_a_helper_beside_the_examples_is_locked_but_never_run_as_one(cli, shop: Path):
    """A module that an example loads passes on the old code too. Run alone it would fail every verify of a right change."""
    draft(shop, {"lib.sh": "want=yes\n", "accept-a.sh": f"# run: sh {HERE}/accept-a.sh\n. {HERE}/lib.sh\ngrep -q $want shipped.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert "examples/lib.sh" in cli(shop, "freeze", "t1")[1]["files"]
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    write(shop, {"shipped.txt": "yes\n"})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]
    assert [item["check"] for item in data["evidence"] if "examples/" in item["check"]] == [f"{HERE}/accept-a.sh"]


def test_a_spike_passes_once_its_decision_is_recorded(cli, shop: Path):
    """The decision is in .factory/, which the base side never puts back: red at freeze and green now is the proof."""
    draft(shop, {"accept-decision.sh": "# run: grep -rqs 't1: a dozen' .factory/intent\n"}, "spike")
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    assert cli(shop, "verify", "t1", "--session", "s")[1]["verdict"] == "fail"
    assert cli(shop, "intent", "append", "--type", "decision", "--source", "event", "--text", "t1: a dozen costs ten percent less")[0] == 0
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]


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
