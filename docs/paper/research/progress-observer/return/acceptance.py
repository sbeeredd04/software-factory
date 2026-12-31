"""Independent checks loaded from the project under test, with disposable git projects."""
import copy
import json
from pathlib import Path
import runpy
import subprocess
import sys

import pytest

ROOT = Path.cwd()
SCRIPT = ROOT / "scripts/observe_progress.py"
sys.path.insert(0, str(ROOT / "tests"))
from conftest import REPO, cli, git, project
from test_runs import S, T, start

assert REPO == ROOT
observer = runpy.run_path(str(SCRIPT))
observe, compare = observer["observe"], observer["compare"]
KEY = "Keep Straße labels"
PASTE = "  KEEP\tSTRASSE\u00a0  Labels  "
NOTE = dict(criterion=KEY, outcome="refuted", evidence="Round trip still drops the label",
            change="Bypassing the cache ruled it out", next="Inspect the formatter")
WATCH = ["README.md"]


@pytest.fixture(autouse=True)
def session(monkeypatch):
    monkeypatch.setenv("FACTORY_NOW", "2026-01-01T00:00:00Z")
    for name in ("CLAUDE_PROJECT_DIR", "CLAUDE_CODE_SESSION_ID", "FACTORY_UNATTENDED"):
        monkeypatch.delenv(name, raising=False)


@pytest.fixture
def lane(cli, project):
    git(project, "switch", "-c", "feat/x")
    start(cli, project)
    return project


def record(cli, root, ticket=T, owner=S, env=None, **fields):
    code, data, _ = cli(root, "progress", ticket, "--record", "--session", owner,
                        stdin=json.dumps({**NOTE, **fields}), env=env)
    assert code == 0 and data["recorded"], data


def read(root, criterion=KEY, watch=WATCH, ticket=T):
    sample = observe(root, ticket, criterion, watch)
    assert sample is not None, "expected a live observation"
    return sample


def expect(first, last, signal, *changes):
    initial = copy.deepcopy((first, last))
    assert compare(first, last) == {"schema": 1, "signal": signal, "changes": list(changes)}
    assert (first, last) == initial


@pytest.mark.parametrize("alias", ["KEEP STRASSE LABELS", " Keep   Straße labels ", PASTE],
                         ids=["casefold", "spaces", "mixed"])
def test_same_scope_is_quiet(lane, alias):
    a, b = read(lane), read(lane, alias)
    expect(a, b, "no_new_evidence")
    assert a["scope"] == b["scope"]


@pytest.mark.parametrize("query, saved, outcome", [
    (KEY, "keep   STRASSE   LABELS", "refuted"),
    (PASTE, KEY, "observed"),
    (KEY, "KEEP STRASSE LABELS", "refuted"),
], ids=["pasted-report", "pasted-query", "case-control"])
def test_matching_report_survives_later_unrelated_note(lane, cli, query, saved, outcome):
    first = read(lane, query)
    record(cli, lane, criterion=saved, outcome=outcome)
    record(cli, lane, criterion="Keep Straße labels!", evidence="Different issue")
    last = read(lane, query)
    assert first["content"] == last["content"]
    expect(first, last, "reported_investigation", "reported_investigation")
    assert len(last["notes"]) == 1


def test_refutation_across_differently_pasted_samples(lane, cli):
    before = read(lane, "  Keep  Straße labels")
    record(cli, lane, criterion="KEEP STRASSE LABELS")
    after = read(lane, "keep STRASSE   labels ")
    expect(before, after, "reported_investigation", "reported_investigation")
    record(cli, lane, criterion="keep   Straße labels", next="Try the decoder")
    expect(after, read(lane), "no_new_evidence")


def test_unchanged_plan_evidence_and_side_issues(lane, cli):
    record(cli, lane)
    old = read(lane)
    assert len(old["notes"]) == 1
    record(cli, lane, next="Try the decoder")
    record(cli, lane, outcome="deferred", evidence="Small layout problem")
    record(cli, lane, outcome="stalled", evidence="No new findings")
    record(cli, lane, criterion="Keep Straße label", outcome="observed", evidence="New data")
    expect(old, read(lane), "no_new_evidence")
    record(cli, lane, change="Disabling the new formatter also failed")
    expect(old, read(lane), "reported_investigation", "reported_investigation")


def test_distinct_criteria_do_not_collide(lane, cli):
    chosen = read(lane)
    for i, other in enumerate(["Keep Straße labels.", "KeepStraße labels", "Keep Straße labéls",
                               "Keep Straße labels stable", "Keep labels Straße"]):
        record(cli, lane, criterion=other, evidence=f"Side issue {i}")
        expect(chosen, read(lane, other), "unknown")
    expect(chosen, read(lane), "no_new_evidence")
    assert observe(lane, T, " \t ", WATCH) is None


def test_scope_and_source_controls(lane, cli):
    initial = read(lane)
    (lane / "extra.txt").write_text("test\n")
    expect(initial, read(lane), "no_new_evidence")
    expect(initial, read(lane, watch=["extra.txt"]), "unknown")
    for key in ("ticket", "session"):
        expect(initial, dict(initial, **{key: "another"}), "unknown")
    (lane / WATCH[0]).write_text("different\n")
    expect(initial, read(lane), "change_to_check", "change_to_check")
    record(cli, lane)
    expect(initial, read(lane), "change_to_check", "change_to_check", "reported_investigation")
    git(lane, "switch", "main")
    expect(initial, observe(lane, T, KEY, WATCH), "unknown")


def test_observer_cannot_change_authority_or_retrigger_stop(project, cli):
    from test_stop_continue import OWNER, SESSION, TICKET, own, setup_committed, stop

    setup_committed(cli, project)
    own(cli, project)
    assert stop(cli, project)["decision"] == "block"
    authority = cli(project, "authority", "show")
    assert authority[0] == 0 and authority[1]
    record(cli, project, TICKET, SESSION, OWNER)

    def files():
        return {path.relative_to(project): (path.stat().st_mtime_ns, path.read_bytes())
                for path in project.rglob("*")
                if ".git" not in path.relative_to(project).parts and path.is_file()}

    saved = files()
    sample = read(project, ticket=TICKET)
    assert len(sample["notes"]) == 1
    expect(sample, read(project, ticket=TICKET), "no_new_evidence")
    result = subprocess.run([sys.executable, "-B", str(SCRIPT), TICKET, "--criterion", KEY,
                             "--watch", *WATCH, "--seconds", "1"],
                            cwd=project, capture_output=True, text=True, check=True, timeout=30)
    assert json.loads(result.stdout) == {"schema": 1, "signal": "no_new_evidence", "changes": []}
    assert not result.stderr
    assert files() == saved
    assert cli(project, "authority", "show") == authority
    assert stop(cli, project, {"stop_hook_active": True}) is None
