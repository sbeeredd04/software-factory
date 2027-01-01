"""factory freeze runs each example once, before nobody can edit it any more, and locks nothing that verify could never pass."""

from __future__ import annotations

import hashlib
import json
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
    ("accept-a.sh", f"# run: bash {HERE}/accept-a.sh\nif true; then (\n", "does not parse"),
    ("accept-a.py", f"# run: python3 -m pytest -q {HERE}/accept-a.py\nassert (1 ==\n", "does not parse"),
    ("accept-a.py", "# run: python3 -m pytest -q\n# at: tests/test_a.py\nassert (1 ==\n", "does not parse"),
    ("accept-a.sh", f"# run: sh {HERE}/accept-a.sh\ngrep x out/log.txt\nno-such-runner\n", "cannot run here"),
    ("accept-a.py", f"# run: python3 -m pytest -q {HERE}/accept-a.py\nVALUE = 1\n", "holds no test"),
    ("accept-a.py", "# run: test -f price.py\n", "passes without the change"),
], ids=["prose", "a torn run line", "a missing program", "broken python", "broken shell", "broken bash", "a broken test",
        "a broken test at its place", "a missing program after a missing file", "no test in it", "passes already"])
def test_an_example_that_could_never_pass_verify_is_not_frozen(cli, shop: Path, name: str, text: str, why: str):
    draft(shop, {name: text, "accept-good.sh": RED})
    said = refusal(cli, shop)
    assert f"{name} {why}" in said and "accept-good.sh" not in said


def test_unittest_cannot_import_the_hidden_ticket_path(cli, shop: Path):
    body = """import unittest
import price

class Price(unittest.TestCase):
    def test_price(self):
        self.assertEqual(price.price(2), 210)
"""
    draft(shop, {"accept-a.py": f"# run: python3 -m unittest {HERE}/accept-a.py\n" + body})
    assert "# at:" in refusal(cli, shop)
    write(shop, {f"{HERE}/accept-a.py": "# run: python3 -m unittest test_price_case.py\n# at: test_price_case.py\n" + body})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0, data
    assert "200 != 210" in data["fails_today"]["examples/accept-a.py"]
    assert not (shop / "test_price_case.py").exists()


def test_unittest_hidden_path_in_linked_worktree(cli, shop: Path):
    body = f"# run: python3 -B -m unittest ./{HERE}/accept-a.py\nimport unittest\n"
    draft(shop, {"accept-a.py": body})
    lane = shop.parent / "side"
    git(shop, "worktree", "add", "-q", "-b", "factory/t1", str(lane))
    assert "# at:" in refusal(cli, lane)
    assert not (shop / ".factory/tickets/t1/examples.lock").exists()


def test_empty_module_error_in_product_code_is_not_a_runner_diagnosis(cli, shop: Path):
    body = f"# run: python3 {HERE}/accept-a.py\nraise ValueError('Empty module name')\n"
    draft(shop, {"accept-a.py": body})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0, data
    assert "Empty module name" in data["fails_today"]["examples/accept-a.py"]


def test_an_example_that_writes_beside_itself_is_not_frozen(cli, shop: Path):
    """An output file in examples/ would be locked with them, and verify's own run of the example changes it."""
    body = f"# run: sh {HERE}/accept-a.sh\ndate > {HERE}/out.txt\necho more >> {HERE}/lib.txt\ntest -f shipped.txt\n"
    draft(shop, {"accept-a.sh": body, "lib.txt": "one\n"})
    for _again in range(2):  # what the first trial run wrote is gone, so the second finds it as well
        said = refusal(cli, shop)
        assert "accept-a.sh writes examples/lib.txt, examples/out.txt into the examples" in said
        assert not (shop / HERE / "out.txt").exists() and (shop / HERE / "lib.txt").read_text() == "one\n"


@pytest.mark.parametrize("line", [
    "sh .factory/tickets/t1/accept-a.sh", "python3 .factory/tickets/t1/examples/accept-b.py", "node --test ./.factory/tickets/t1/a.test.mjs",
    "python3 -m pytest -q .factory/tickets/t1/accept-a.py::test_a", "cd tests && python3 -B ../.factory/tickets/t1/accept-a.py",
    "npx --no-install jest .factory/tickets/t1/accept-a.test.js",
], ids=["sh", "python", "node", "pytest", "after a cd", "another runner"])
def test_a_run_line_that_names_a_missing_path_under_the_factory_folder_is_a_slip(cli, shop: Path, line: str):
    """The change is what lies outside .factory/, so it never adds that file, and no exit code of the program says so."""
    draft(shop, {"accept-a.sh": f"# run: {line}\ntest -f shipped.txt\n"})
    assert "on its run line, which is not there" in refusal(cli, shop)


def test_a_spike_may_name_the_decision_it_will_write(cli, shop: Path):
    draft(shop, {"accept-a.sh": "# run: test -f .factory/tickets/t1/decision.md\n"}, "spike")
    assert cli(shop, "freeze", "t1")[0] == 0


def test_a_spike_adds_no_example_after_the_freeze(cli, shop: Path):
    draft(shop, {"accept-a.sh": f"# run: python3 {HERE}/accept-b.py\n"}, "spike")
    assert f"names {HERE}/accept-b.py on its run line" in refusal(cli, shop)


NODE = pytest.mark.skipif(shutil.which("node") is None, reason="node is not installed")
IMPORTS = (f"// run: node --test {HERE}/accept-a.test.mjs\nimport test from 'node:test'\n"
           "import {{ {} }} from '../../../../price.mjs'\ntest('a dozen', () => {})\n")


@pytest.mark.parametrize("name, text", [
    ("accept-a.sh", "# run: sh scripts/release.sh --dry-run\n"),
    ("accept-a.sh", f"# run: sh {HERE}/accept-a.sh\n./bin/release --dry-run\n"),
    ("accept-a.py", f"# run: python3 {HERE}/accept-a.py\nimport json\ncompile('{{', 'said by the product', 'eval')\n"),
    ("accept-a.sh", f"# run: sh {HERE}/accept-a.sh\ntrap 'echo cleaned up >&2' EXIT\nsh scripts/release.sh --dry-run\n"),
    ("accept-a.sh", f"# run: bash {HERE}/accept-a.sh\ndiff <(cat price.py) <(echo 1080)\n"),
    ("accept-a.sh", f"# run: cd tests && bash -e ../{HERE}/accept-a.sh\ndiff <(cat ../price.py) <(echo 1080)\n"),
    ("accept-a.js", f"// run: sh tools/jsx.sh {HERE}/accept-a.js\nconst page = <b>1080</b>\n"),
    pytest.param("accept-a.js", f"// run: node --import=./tools/jsx.mjs {HERE}/accept-a.js\nconst page = <b>1080</b>\n", marks=NODE),
    pytest.param("accept-a.test.mjs", IMPORTS.format("dozen", "dozen()"), marks=NODE),
    pytest.param("accept-a.test.mjs", IMPORTS.format("price", "JSON.parse('Name: shop')"), marks=NODE),
], ids=["a script to come", "a program to come", "a syntax error at run time", "a trap that prints last", "bash", "bash in a folder",
        "a runner of the project", "a loader for node", "an export to come", "JSON to come"])
def test_an_example_that_fails_only_for_what_the_change_will_add_is_frozen(cli, shop: Path, name: str, text: str):
    """Missing behaviour is what an example is for. Only the program on its run line says that it does not parse."""
    write(shop, {"price.mjs": "export const price = (n) => n * 100\n", "package.json": '{"type": "module"}\n', "tools/jsx.sh": "exit 1\n"})
    draft(shop, {name: text})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0 and data["fails_today"][f"examples/{name}"].startswith("exit "), data


@pytest.mark.parametrize("name, text", [
    ("accept-a dozen.sh", "python3 -c 'from price import price; assert price(12) == 1080'\n"),
    ("accept-it's $HOME; (one).py", "import sys\nsys.path.insert(0, '.')\nfrom price import price\nassert price(12) == 1080\n"),
], ids=["a space", "what a shell would read"])
def test_an_example_without_a_run_line_runs_whatever_its_name_is(cli, shop: Path, name: str, text: str):
    draft(shop, {name: text})
    (shop / HERE / name).chmod(0o755)  # a python file that may be executed is still no shell script
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert "Error" in cli(shop, "freeze", "t1")[1]["fails_today"][f"examples/{name}"]
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    write(shop, {"price.py": "def price(n):\n    return n * 90 if n == 12 else n * 100\n"})
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    assert data["verdict"] == "pass", data["evidence"]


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


@pytest.mark.parametrize("later", ["spike", "refactor", "chore"])
def test_how_an_example_is_judged_is_fixed_when_it_is_frozen(cli, shop: Path, later: str):
    """ticket.md stays open to edits. Another kind written there after the freeze does not switch the base side off."""
    write(shop, {".gitignore": "build/\n"})
    draft(shop, {"accept-a.sh": "# run: test -f build/out.txt\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "full")[0] == 0
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "run", "advance", "t1", "build", "--session", "s")[0] == 0
    (shop / "build").mkdir()
    (shop / "build/out.txt").write_text("made by hand\n")
    (shop / ".factory/tickets/t1/ticket.md").write_text(f"---\nkind: {later}\n---\n\nShip it.\n")
    data = cli(shop, "verify", "t1", "--session", "s")[1]
    judged = {item["check"]: (item["result"], item["detail"]) for item in data["evidence"]}[f"{HERE}/accept-a.sh"]
    assert data["verdict"] == "fail" and judged[0] == "fail" and "passes on the base" in judged[1], data["evidence"]


def test_a_ticket_frozen_again_is_judged_by_its_kind_then(cli, shop: Path):
    draft(shop, {"accept-a.sh": RED})
    assert cli(shop, "freeze", "t1")[0] == 0
    write(shop, {".factory/tickets/t1/ticket.md": "---\nkind: bug\n---\n\nShip it.\n"})
    assert cli(shop, "ticket", "show", "t1")[1]["kind"] == "feature"
    assert cli(shop, "freeze", "t1")[0] == 0
    assert cli(shop, "ticket", "show", "t1")[1]["kind"] == "bug"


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


def test_before_build_records_base_and_lock(cli, shop: Path):
    draft(shop, {"accept-a.sh": RED})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    code, data = cli(shop, "freeze", "t1", "--before-build")[:2]
    assert code == 0, data
    lock = (shop / ".factory/tickets/t1/examples.lock").read_bytes()
    assert data["baseline"] == {"base_sha": git(shop, "rev-parse", "HEAD"), "lock": hashlib.sha256(lock).hexdigest()}
    assert data["fails_today"]["examples/accept-a.sh"]
    record = json.loads((shop / ".factory/runs/t1.json").read_text())
    assert record["history"][-1]["detail"] == data["baseline"]


@pytest.mark.parametrize("mode", ["edited", "staged", "index_only", "untracked", "committed", "wrong_branch", "no_run"])
def test_before_build_refuses_mixed_work_without_discarding_it(cli, shop: Path, mode: str):
    draft(shop, {"accept-a.sh": RED})
    if mode != "no_run":
        assert cli(shop, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    path = shop / "price.py"
    if mode == "wrong_branch":
        git(shop, "switch", "-qc", "elsewhere")
    elif mode == "committed":
        write(shop, {"price.py": "new = True\n"})
    elif mode == "untracked":
        path = shop / "extra.py"
        path.write_text("changed = True\n")
    elif mode != "no_run":
        path.write_text("changed = True\n")
        if mode in ("staged", "index_only"):
            git(shop, "add", "price.py")
        if mode == "index_only":
            path.write_text(git(shop, "show", "HEAD:price.py") + "\n")
    before = path.read_bytes(), git(shop, "diff", "--cached")
    code, data = cli(shop, "freeze", "t1", "--before-build")[:2]
    assert code == 1 and data["error"]["code"] == "baseline_changed", data
    assert not (shop / ".factory/tickets/t1/examples.lock").exists()
    assert (path.read_bytes(), git(shop, "diff", "--cached")) == before


def test_before_build_checks_again_after_example_execution(cli, shop: Path):
    draft(shop, {"accept-a.sh": "# run: echo changed > price.py && git add price.py && exit 1\n"})
    assert cli(shop, "begin", "t1", "--session", "s", "--lane", "fast")[0] == 0
    code, data = cli(shop, "freeze", "t1", "--before-build")[:2]
    assert code == 1 and data["error"]["code"] == "baseline_changed", data
    assert not (shop / ".factory/tickets/t1/examples.lock").exists()


def test_a_spike_cannot_replace_a_red_example_with_a_skip():
    from factory_cli.verify_examples import _judge_spike

    run = {"result": "pass", "code": 0, "output": "1 skipped in 0.01s"}
    item = _judge_spike("decision", "pytest", "exit 1", run)
    assert item["result"] == "fail" and "1 skipped" in item["detail"]


def test_the_locked_failure_keeps_the_cause_before_a_long_stack(cli, shop: Path):
    draft(shop, {"accept-report.py": """print("Checking order totals")
print("Preparing items " * 35)
print("TypeError: total is not a function")
print("    at run (lib/report.js:12:34)")
print("    at test (lib/suite.js:77:42)\\n" * 15)
raise SystemExit(1)
"""})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0, data
    saved = json.loads((shop / ".factory/tickets/t1/examples.lock").read_text())
    detail = data["fails_today"]["examples/accept-report.py"]
    assert saved["red_at_freeze"]["examples/accept-report.py"] == detail
    assert detail.startswith("exit 1: Checking order totals") and len(detail) <= 248
    assert "TypeError: total is not a function" in detail


def test_a_hidden_exception_cannot_displace_the_final_assertion(cli, shop: Path):
    draft(shop, {"accept-price.py": """print("Receipt details " * 40)
print("ValueError: missing field in /" + "home/example/receipt")
print("test line " * 40)
print("RuntimeError: total unavailable")
print("FAILED tests/test_price.py::test_total - expected 41 but got 40")
raise SystemExit(1)
"""})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0, data
    detail = data["fails_today"]["examples/accept-price.py"]
    assert "ValueError: missing field in /…/receipt" in detail and "home/example" not in detail
    assert "RuntimeError: total unavailable" in detail and len(detail) <= 248
    assert detail.endswith("FAILED tests/test_price.py::test_total - expected 41 but got 40")


def test_repeated_banners_cannot_mix_failure_streams(cli, shop: Path):
    draft(shop, {"accept-price.py": """import sys
print("=" * 100)
print("ValueError: unrelated notice")
print("=" * 100, file=sys.stderr)
print("TypeError: invalid total", file=sys.stderr)
print("report line " * 50, file=sys.stderr)
raise SystemExit(1)
"""})
    code, data = cli(shop, "freeze", "t1")[:2]
    assert code == 0, data
    detail = data["fails_today"]["examples/accept-price.py"]
    assert "unrelated notice" not in detail and "TypeError: invalid total" in detail
