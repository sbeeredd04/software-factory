"""factory-ship module: the report script and the plugin's static shape."""

from __future__ import annotations

import copy
import importlib.machinery
import importlib.util
import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from conftest import PLUGIN, REPO
from factory_cli import modules

SHIP = REPO / "plugins" / "factory-ship"
REPORT = SHIP / "bin" / "factory-ship-report"


def _load_report():
    loader = importlib.machinery.SourceFileLoader("factory_ship_report", str(REPORT))
    spec = importlib.util.spec_from_loader(loader.name, loader)
    module = importlib.util.module_from_spec(spec)
    saved, sys.dont_write_bytecode = sys.dont_write_bytecode, True  # keep bin/ clean
    try:
        loader.exec_module(module)
    finally:
        sys.dont_write_bytecode = saved
    return module


report = _load_report()

CLEAN = {
    "integration_branch": "dev",
    "run": {
        "schema": 1, "ticket": "T-1", "branch": "feat/t-1", "phase": "report", "tier": "low",
        "history": [
            {"at": "2026-01-01T00:00:00Z", "phase": "verify", "event": "verdict",
             "detail": {"verdict": "fail", "evidence": []}},
            {"at": "2026-01-01T00:01:00Z", "phase": "integrate", "event": "verdict",
             "detail": {"verdict": "pass", "evidence": [],
                        "binding": {"head": "a" * 40, "tree": "b" * 40}}},
        ],
    },
    "verify_lock": {"ok": True, "mismatches": []},
    "tier": {"tier": "low", "computed": "low", "reasons": []},
    "pr": {"number": 7, "url": "https://example.com/pr/7", "state": "OPEN", "isDraft": False,
           "baseRefName": "dev", "headRefName": "feat/t-1", "mergeable": "MERGEABLE",
           "reviewDecision": "", "headRefOid": "c" * 40},
    "revision": {"head": "c" * 40, "tree": "b" * 40},
    "checks": [{"name": "tests", "state": "SUCCESS", "bucket": "pass"},
               {"name": "docs", "state": "SKIPPED", "bucket": "skipping"}],
    "review_threads": [{"isResolved": True, "path": "a.py"}],
    "behind": 0,
}


_DELETE = object()


def seeded(path: tuple, value: object) -> dict:
    """A copy of CLEAN with one value replaced, or removed when value is _DELETE."""
    bundle = copy.deepcopy(CLEAN)
    target = bundle
    for key in path[:-1]:
        target = target[key]
    if value is _DELETE:
        del target[path[-1]]
    else:
        target[path[-1]] = value
    return bundle

# Each seeded failing condition and the item that must block it.
FAILING = [
    (("run", "phase"), "verify", "verify_pass"),
    (("run", "phase"), "ground", "verify_pass"),
    (("run", "history"), [], "verify_pass"),
    (("run",), _DELETE, "verify_pass"),
    (("verify_lock",), {"ok": False, "mismatches": [{"path": "accept-1", "reason": "changed"}]}, "examples_lock"),
    (("verify_lock",), {"error": {"code": "no_lock", "message": "no lock"}}, "examples_lock"),
    (("verify_lock",), _DELETE, "examples_lock"),
    (("pr",), None, "pr_open"),
    (("pr", "state"), "CLOSED", "pr_open"),
    (("pr", "isDraft"), True, "pr_open"),
    (("pr", "baseRefName"), "main", "pr_open"),
    (("pr", "headRefName"), "other", "pr_open"),
    (("checks",), [{"name": "tests", "state": "FAILURE", "bucket": "fail"}], "ci_checks"),
    (("checks",), [{"name": "tests", "state": "PENDING", "bucket": "pending"}], "ci_checks"),
    (("checks",), [{"name": "tests", "state": "CANCELLED", "bucket": "cancel"}], "ci_checks"),
    (("checks",), _DELETE, "ci_checks"),
    (("checks",), [], "ci_checks"),
    (("pr", "mergeable"), "CONFLICTING", "mergeable"),
    (("pr", "mergeable"), "UNKNOWN", "mergeable"),
    (("pr", "reviewDecision"), "CHANGES_REQUESTED", "review"),
    (("pr", "reviewDecision"), "REVIEW_REQUIRED", "review"),
    (("review_threads",), [{"isResolved": False, "path": "a.py"}], "review_threads"),
    (("review_threads",), _DELETE, "review_threads"),
    (("behind",), 3, "up_to_date"),
    (("behind",), True, "up_to_date"),
    (("behind",), _DELETE, "up_to_date"),
    (("pr", "reviewDecision"), _DELETE, "review"),
]


@pytest.mark.parametrize("number", [_DELETE, None, "1", 0, -1, True])
def test_pr_requires_a_positive_number(number):
    result = report.evaluate(seeded(("pr", "number"), number))
    assert result["verdict"] == "hold"
    assert [item["id"] for item in result["blocking"]] == ["pr_open"]


@pytest.mark.parametrize(("name", "head", "observed", "tree", "expected"), [
    ("verified_after_commit", "a", "a", "b", "ship"),
    ("verified_before_commit", "c", "c", "b", "ship"),
    ("reworded_same_tree", "d", "d", "b", "ship"),
    ("stale_proof_after_reword", "d", "c", "b", "hold"),
    ("same_branch_new_tree", "e", "e", "f", "hold"),
    ("pre_edit_head", "a", "a", "f", "hold"),
    ("missing_pr_head", None, "c", "b", "hold"),
    ("missing_commit_proof", "c", None, None, "hold"),
])
def test_revision_cli(name, head, observed, tree, expected):
    bundle = copy.deepcopy(CLEAN)
    if head:
        bundle["pr"]["headRefOid"] = head * 40
    else:
        del bundle["pr"]["headRefOid"]
    if observed:
        bundle["revision"] = {"head": observed * 40, "tree": tree * 40}
    else:
        del bundle["revision"]
    proc = run_script(stdin=json.dumps(bundle))
    result = json.loads(proc.stdout)
    blockers = [b["id"] for b in result["blocking"]]
    print(name, proc.returncode, result["verdict"], blockers)
    assert (proc.returncode, result["verdict"]) == (0, expected)
    assert blockers == (["verify_pass"] if expected == "hold" else [])


@pytest.mark.parametrize("value", [_DELETE, None, "", " ", 1, True, [], {}, "a" * 7,
                                    "0" * 40, "x" * 40, "a" * 41, "a" * 40 + "\n"])
@pytest.mark.parametrize("pair", ["head", "tree"])
def test_invalid_even_when_equal(value, pair):
    bundle = copy.deepcopy(CLEAN)
    other, key = ((bundle["pr"], "headRefOid") if pair == "head"
                  else (bundle["run"]["history"][-1]["detail"]["binding"], "tree"))
    if value is _DELETE:
        del other[key], bundle["revision"][pair]
    else:
        other[key] = bundle["revision"][pair] = value
    result = report.evaluate(bundle)
    assert result["verdict"] == "hold"
    assert [b["id"] for b in result["blocking"]] == ["verify_pass"]


@pytest.mark.parametrize("value", [_DELETE, None, {}, [], 1, {"error": {"code": "missing"}}])
def test_binding_and_observation_required(value):
    for path in (("revision",), ("run", "history", -1, "detail", "binding")):
        assert report.evaluate(seeded(path, value))["verdict"] == "hold"


def test_only_the_last_verdict_can_bind_a_tree():
    bundle = copy.deepcopy(CLEAN)
    history = bundle["run"]["history"]
    history.append({"event": "verdict", "detail": {"verdict": "pass"}})
    assert report.evaluate(bundle)["verdict"] == "hold"
    history[-1]["detail"]["binding"] = {"tree": "f" * 40}
    assert report.evaluate(bundle)["verdict"] == "hold"
    history[-1]["detail"] = {"verdict": "fail", "binding": {"tree": "b" * 40}}
    assert report.evaluate(bundle)["verdict"] == "hold"


def test_sha256_objects_need_consistent_widths():
    bundle = copy.deepcopy(CLEAN)
    bundle["pr"]["headRefOid"] = bundle["revision"]["head"] = "c" * 64
    assert report.evaluate(bundle)["verdict"] == "hold"
    bundle["run"]["history"][-1]["detail"]["binding"]["tree"] = bundle["revision"]["tree"] = "b" * 64
    assert report.evaluate(bundle)["verdict"] == "ship"


def test_clean_bundle_ships():
    result = report.evaluate(copy.deepcopy(CLEAN))
    assert (result["verdict"], result["blocking"]) == ("ship", [])


@pytest.mark.parametrize("value", [_DELETE, None, "", "  ", "feat/with space", True, 1, [], {}, "topic..foo",
                                    "/topic", "foo.lock", "a//b", "a/.hidden", "a/", "bad.", "a@{1}", "ab:cd"])
@pytest.mark.parametrize("side", ["head", "base"])
def test_matching_missing_or_invalid_branch_names_hold(value, side):
    bundle = copy.deepcopy(CLEAN)
    owner, name, ref = ((bundle["run"], "branch", "headRefName") if side == "head"
                        else (bundle, "integration_branch", "baseRefName"))
    if value is _DELETE:
        del owner[name], bundle["pr"][ref]
    else:
        owner[name] = bundle["pr"][ref] = value
    result = report.evaluate(bundle)
    assert result["verdict"] == "hold"
    assert [item["id"] for item in result["blocking"]] == ["pr_open"]


@pytest.mark.parametrize(("path", "value", "item"), FAILING)
def test_each_failing_condition_holds(path, value, item):
    result = report.evaluate(seeded(path, value))
    assert result["verdict"] == "hold"
    assert item in [b["id"] for b in result["blocking"]]


@pytest.mark.parametrize(("path", "value", "item"), FAILING)
def test_every_blocker_names_a_fix(path, value, item):
    bundle = seeded(path, value)
    blocking = report.evaluate(bundle)["blocking"]
    assert all(b["fix"] for b in blocking)


def test_high_tier_is_reported_but_does_not_block():
    result = report.evaluate(seeded(("tier", "tier"), "high"))
    tier = next(i for i in result["items"] if i["id"] == "tier")
    assert (result["verdict"], tier["required"], tier["detail"]) == ("ship", False, "tier high")


def test_approved_review_ships():
    assert report.evaluate(seeded(("pr", "reviewDecision"), "APPROVED"))["verdict"] == "ship"


def test_no_checks_reported_holds():
    result = report.evaluate(seeded(("checks",), []))
    assert (result["verdict"], [b["id"] for b in result["blocking"]]) == ("hold", ["ci_checks"])


def test_empty_bundle_holds_on_every_required_item():
    blocking = {b["id"] for b in report.evaluate({})["blocking"]}
    expected = {"verify_pass", "examples_lock", "pr_open", "ci_checks",
                "mergeable", "review", "review_threads", "up_to_date"}
    assert blocking == expected


def run_script(*args: str, stdin: str | None = None) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(REPORT), *args], input=stdin,
                          capture_output=True, text=True, check=False)


def test_script_reads_stdin_and_prints_sorted_json():
    proc = run_script(stdin=json.dumps(CLEAN))
    assert (proc.returncode, json.loads(proc.stdout)["verdict"]) == (0, "ship")


def test_script_output_is_deterministic(tmp_path: Path):
    bundle = tmp_path / "bundle.json"
    bundle.write_text(json.dumps(seeded(("behind",), 2)), encoding="utf-8")
    first, second = run_script("--input", str(bundle)), run_script("--input", str(bundle))
    assert first.stdout == second.stdout == report.dumps(json.loads(first.stdout))


def test_script_runs_as_an_executable():
    proc = subprocess.run([str(REPORT)], input=json.dumps(CLEAN), capture_output=True,
                          text=True, check=False)
    assert (proc.returncode, json.loads(proc.stdout)["verdict"]) == (0, "ship")


def test_script_hold_exits_zero():
    proc = run_script(stdin=json.dumps(seeded(("pr",), None)))
    assert (proc.returncode, json.loads(proc.stdout)["verdict"]) == (0, "hold")


@pytest.mark.parametrize("text", ["not json", "[1, 2]", ""])
def test_script_rejects_malformed_bundle(text: str):
    proc = run_script(stdin=text)
    assert (proc.returncode, json.loads(proc.stdout)["error"]["code"]) == (1, "invalid_bundle")


def test_script_rejects_missing_file(tmp_path: Path):
    proc = run_script("--input", str(tmp_path / "absent.json"))
    assert proc.returncode == 1


def test_module_check_passes_with_core(tmp_path: Path):
    root = tmp_path / "market"
    shutil.copytree(PLUGIN, root / "plugins" / "factory",
                    ignore=shutil.ignore_patterns("__pycache__"))
    shutil.copytree(SHIP, root / "plugins" / "factory-ship")
    (root / ".claude-plugin").mkdir()
    market = {"name": "test", "owner": {"name": "test"}, "plugins": [
        {"name": "factory", "source": "./plugins/factory"},
        {"name": "factory-ship", "source": "./plugins/factory-ship"},
    ]}
    (root / ".claude-plugin" / "marketplace.json").write_text(json.dumps(market), encoding="utf-8")
    assert modules.check(root)["problems"] == []


def test_plugin_json_declares_core_dependency():
    doc = json.loads((SHIP / ".claude-plugin" / "plugin.json").read_text(encoding="utf-8"))
    assert (doc["name"], doc["version"], doc["dependencies"]) == ("factory-ship", "1.1.0-rc.4", ["factory"])


def test_skill_lint_passes():
    proc = subprocess.run([sys.executable, str(REPO / "scripts" / "skill_lint.py"), str(SHIP)],
                          capture_output=True, text=True, check=False)
    assert json.loads(proc.stdout)["problems"] == []


@pytest.mark.parametrize("case", ["check-trigger-positive", "check-trigger-negative",
                                  "check-behaviour-hold"])
def test_eval_cases_have_prompt_and_graders(case: str):
    folder = SHIP / "evals" / case
    graders = sorted((folder / "graders").glob("*.md"))
    assert (folder / "prompt.md").is_file() and graders


@pytest.mark.parametrize(("bucket", "state", "cause", "next_step"), [
    ("pending", "IN_PROGRESS", "running", "Recheck"),
    ("pending", "QUEUED", "queued", "Recheck"),
    ("pending", "PENDING", "pending", "Recheck"),
    ("fail", "FAILURE", "failed", "Inspect"),
    ("cancel", "CANCELLED", "cancelled", "Inspect"),
    ("unrecognized", "UNKNOWN", "unknown", "Gather"),
])
def test_check_reports_observed_cause_and_one_action(bucket, state, cause, next_step):
    checks = [{"name": "build", "state": state, "bucket": bucket}]
    proc = run_script(stdin=json.dumps(seeded(("checks",), checks)))
    result = json.loads(proc.stdout)
    assert (proc.returncode, result["verdict"]) == (0, "hold")
    blocker, = result["blocking"]
    assert blocker["id"] == "ci_checks"
    assert cause in blocker["detail"] and "build" in blocker["detail"]
    assert blocker["fix"].startswith(next_step)
    if bucket == "pending":
        assert "fix" not in blocker["fix"].lower()


def test_pending_ci_cannot_hide_failed_check_or_review_request():
    bundle = seeded(("pr", "reviewDecision"), "REVIEW_REQUIRED")
    bundle["checks"] = [{"name": "qa", "bucket": "pending", "state": "QUEUED"},
                        {"name": "test", "bucket": "fail", "state": "FAILURE"}]
    ci, review = report.evaluate(bundle)["blocking"]
    assert ci["detail"].startswith("failed") and "queued" in ci["detail"]
    assert ci["fix"].startswith("Inspect")
    assert "reviewer" in review["fix"].lower() and "changes" not in review["fix"].lower()


def test_unreadable_evidence_is_not_a_conflict_or_review_demand():
    bundle = seeded(("pr", "reviewDecision"), None)
    bundle["pr"]["mergeable"] = "UNKNOWN"
    bundle["checks"] = [None, {}, {"bucket": ["pending"]}]
    ci, merge, review = report.evaluate(bundle)["blocking"]
    assert ci["fix"].startswith("Gather")
    assert "rebase" not in merge["fix"].lower()
    assert "reviewer" not in review["fix"].lower()
    assert "required review" not in review["fix"].lower()
