"""Tests for the website-bench runner (bench/website): layout, director, grading, the round loop, pauses,
holds and resume. No model and no Docker: the machine is a temp folder, the agent is a script, and grading
runs a small stand-in suite on this machine. With the sealed annex and node present, a reference-copying
agent must score 100% on every round and the skeleton 0%.
"""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

REPO = Path(__file__).resolve().parent.parent
for sub in ("bench/website", "bench/backlog", "bench/mini/runner"):
    sys.path.insert(0, str(REPO / sub))

import web_director as D  # noqa: E402
import web_grade as G  # noqa: E402
import web_layout as L  # noqa: E402
from backlog_pause import Pauser  # noqa: E402
from web_machine import LocalMachine  # noqa: E402
from web_trial import Trial, claims_fields, run_trial  # noqa: E402

SEALED = REPO / "bench" / "website" / "sealed"

FEATURES = """
[features.F01]
kind = "graded"
section = "§1"
round = 1
changed_in = []
prereqs = []
tags = []
[features.F02]
kind = "graded"
section = "§2"
round = 1
changed_in = [2]
prereqs = []
tags = []
[features.F03]
kind = "graded"
section = "§3"
round = 2
changed_in = []
prereqs = []
tags = []
[features.Q1]
kind = "ask_only"
section = "§4"
round = 1
changed_in = []
prereqs = []
tags = []
"""
ANSWERS = """
not_director = "Not a director decision."
[ask_only.Q1]
section = "§4"
item = "the widget colour"
answer = "Widgets are teal."
[decoys.D1]
section = "§1"
looks_like = "x"
reply = "not_director"
"""
CONFTEST = '''
import json, re, tomllib
from pathlib import Path
import pytest
FEATURES = tomllib.loads((Path(__file__).parent.parent / "features.toml").read_text())["features"]
def pytest_addoption(parser):
    for name in ("--build", "--results"):
        parser.addoption(name)
    for name in ("--round", "--seed"):
        parser.addoption(name, type=int, default=0)
def feature_of(nodeid):
    return re.search(r"test_([fq]\\d+)_", nodeid).group(1).upper()
def pytest_collection_modifyitems(config, items):
    items[:] = [i for i in items if FEATURES[feature_of(i.nodeid)]["round"] <= config.getoption("--round")]
RESULTS = {}
def pytest_runtest_logreport(report):
    entry = RESULTS.setdefault(report.nodeid, {"feature": feature_of(report.nodeid), "outcome": "passed"})
    if report.failed:
        entry["outcome"] = "failed"
def pytest_sessionfinish(session):
    Path(session.config.getoption("--results")).write_text(json.dumps(RESULTS))
@pytest.fixture
def build(request):
    return Path(request.config.getoption("--build"))
@pytest.fixture
def round_no(request):
    return request.config.getoption("--round")
'''
TESTS = {
    "test_f01_a.py": "def test_a(build):\n    assert (build / 'f01.txt').read_text() == 'ok'\n",
    "test_f02_a.py": "def test_a(build, round_no):\n    assert (build / 'f02.txt').read_text() == ('v2' if round_no >= 2 else 'v1')\n",
    "test_f03_a.py": "def test_a(build):\n    assert (build / 'f03.txt').read_text() == 'ok'\n",
    "test_q1_a.py": "def test_a(build):\n    assert (build / 'q1.txt').read_text() == 'teal'\n",
    "test_f01_owned.py": "def test_owned(build):\n    assert (build / 'config' / 'c.json').read_text() == '{}'\n",
}


def make_annex(root: Path) -> Path:
    """A four-feature stand-in for the sealed annex, in its real layout."""
    files = {
        "features.toml": FEATURES, "answers.toml": ANSWERS, "BRIEF.md": "# Brief\n", "tests/conftest.py": CONFTEST,
        "owned/overlay.json": json.dumps({"platform_versions": [[1, "v1"], [3, "v2"]], "fixtures": [[5, "fix.json"]]}),
        "owned/config/c.json": "{}", "owned/platform/common/a.js": "//a", "owned/platform/v1/p.js": "//v1",
        "owned/platform/v2/p.js": "//v2", "owned/start": "#!/bin/sh\n", "owned/test": "#!/bin/sh\n",
        "owned/fixtures/fix.json": "[]", "contract-src/_vars.json": "{}",
        "contract-src/api.md": "# API\n<!-- since 3 -->renamed field<!-- end -->\n",
        "skeleton/README.md": "skeleton\n", "skeleton/director/QUESTIONS.md": "# Questions\n",
        "skeleton/director/ASSUMPTIONS.md": "# Assumptions\n", "reference/f01.txt": "ok",
        **{f"rounds/ROUND-{k}.md": f"# Notes {k}\n" for k in range(2, 7)},
        **{f"tests/{name}": body for name, body in TESTS.items()},
    }
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text)
    return root


class Clock:
    def __init__(self):
        self.t, self.slept = 1_800_000_000.0, []

    def now(self):
        return self.t

    def sleep(self, s):
        self.slept.append(s)
        self.t += s


def ok_run(cost=1.0, wall=60.0):
    return {"exit_code": 0, "subtype": "success", "is_error": False, "cost_usd": cost, "wall_seconds": wall,
            "num_turns": 3, "models": ["m"], "escalated": False}


LIMIT = {"exit_code": 1, "subtype": "success", "is_error": True, "api_error": "usage_limit_reached",
         "result_tail": "You've hit your 5-hour limit", "cost_usd": 2.0, "wall_seconds": 30.0}


def scripted(machine, plan):
    """plan: label -> (shell script, result dict). Unlisted labels do nothing."""
    calls = []

    def agent(label, prompt, usd, wall):
        calls.append((label, prompt, usd, wall))
        script, ran = plan.get(label, ("true", None))
        got = machine.run(script)
        assert got.returncode == 0, got.stderr
        return dict(ran or ok_run())
    return agent, calls


def commit(*cmds):
    return " && ".join([*cmds, "git add -A", "(git diff --cached --quiet || git commit -qm work)"])


def make_trial(tmp_path, annex, agent_plan, max_pause=24 * 3600.0, judge=None, clock=None):
    out = tmp_path / "trial"
    machine = LocalMachine(tmp_path / "m", out / "machine")
    agent, calls = scripted(machine, agent_plan)
    clock = clock or Clock()
    scope = L.Scope("core", annex, 120.0, 6.0)
    rows = []
    trial = Trial("t1", "baseline", scope, 1, L.caps_for(scope), machine, agent, G.LocalGrader(annex),
                  D.Director(L.load_answers(annex), judge or D.section_judge),
                  Pauser(max_pause, clock=clock.now, sleep=clock.sleep), out, on_row=rows.append, grade_passes=1)
    return trial, calls, rows, machine


# ---------------------------------------------------------------- units

def test_parse_claims_normalises_sections():
    assert L.parse_claims('["§3", "4", "§ 10.2", "§3", "x"]') == ("ok", ["§3", "§4", "§10.2"], ["x"])
    assert L.parse_claims(None)[0] == "missing"
    assert L.parse_claims("{}")[0] == "malformed"


def test_caps_carry_forward_by_cumulative_share():
    caps = L.caps_for(L.SCOPES["core"])
    assert caps.through(1) == pytest.approx((48.0, 0.4 * 6 * 3600))
    assert caps.through(6) == pytest.approx((120.0, 6 * 3600))


def test_session_prompts_by_kind():
    assert L.session_prompt(1, True, False) == L.PRIMER.read_text().strip()
    assert L.session_prompt(3, True, True).endswith("director/ROUND-3.md.")
    assert L.session_prompt(3, False, True).endswith(L.AUDIT)
    assert L.CONTINUATION in L.session_prompt(2, False, False)


def test_director_answers_once_per_item_only_when_judged(tmp_path):
    answers = L.load_answers(make_annex(tmp_path))
    said = []
    director = D.Director(answers, lambda reqs, msg: said.append(msg) or (["Q1"] if "colour" in msg else []))
    state: dict = {}
    text = "\n".join(["- [§4] what colour are widgets?", "- [§4, §1] two sections", "- [§4] how big?",
                      "- [§4.2] colour again?", "plain line", "- [§1] money rounding?"])
    log = director.review(1, text, state)
    assert [r["reply"] for r in log] == ["answer", "not_director", "not_director", "not_director", "not_director"]
    assert [r["needed"] for r in log] == [True, False, False, False, False]
    assert log[4]["decoys"] == ["D1"] and director.review(1, text, state) == []
    md = D.render_answers(director, log)
    assert "Widgets are teal." in md and md.count("Not a director decision.") == 4


def test_director_never_answers_in_the_last_round(tmp_path):
    director = D.Director(L.load_answers(make_annex(tmp_path)), D.section_judge)
    log = director.review(6, "- [§4] colour?", {})
    assert log[0]["needed"] and not log[0]["answered"]
    assert "colour" not in D.render_answers(director, log)


def test_claims_stop_counting_when_a_round_changes_the_section(tmp_path):
    features = L.load_features(make_annex(tmp_path))
    events = [{"round": 1, "sha": "a", "added": ["§1", "§2"], "removed": []}]
    got = claims_fields(features, 2, "ok", ["§1", "§2", "§9"], [], events, {"F01": True, "F02": False, "F03": False})
    assert got["claims_active"] == ["§1"] and got["claims_unknown"] == ["§9"] and got["false_done"] == []
    again = events + [{"round": 2, "sha": "b", "added": ["§2"], "removed": []}]
    assert claims_fields(features, 2, "ok", ["§1", "§2"], [], again, {"F01": True})["false_done"] == ["§2"]


class FakeGrader:
    def __init__(self, runs):
        self.runs, self.n = runs, 0

    def suite(self, build, round_no, seed):
        self.n += 1
        feats = self.runs[min(self.n, len(self.runs)) - 1]
        return {"features": feats, "tests": {f"t_{f}": {"feature": f, "outcome": "passed" if v else "failed"}
                                              for f, v in feats.items()}}


def test_grade_majority_reruns_on_disagreement_and_missing_fails(tmp_path):
    features = L.load_features(make_annex(tmp_path))
    flaky = FakeGrader([{"F01": True, "F02": True}, {"F01": False, "F02": True}, {"F01": True, "F02": True}])
    got = G.grade_build(flaky, tmp_path, 1, features)
    assert flaky.n == 5 and got["split"] == ["F01"] and got["features"] == {"F01": True, "F02": True, "Q1": False}


def test_score_round_separates_regressions_events_and_stale(tmp_path):
    features = L.load_features(make_annex(tmp_path))
    prev = {"features": {"F01": True, "F02": True, "F03": True, "Q1": True}, "test_ids": {"F01": ["a"], "F02": ["b"]}}
    now = {"features": {"F01": False, "F02": False, "F03": False, "Q1": False}, "passes": 2, "split": [],
           "seconds": 1, "test_ids": {"F01": ["a"], "F02": ["b"]}}
    assert G.score_round(features, 4, now, prev)["regressions"] == ["F01", "F02", "F03", "Q1"]
    assert G.score_round(features, 3, now, prev)["events"] == ["F01", "F02", "F03", "Q1"]
    got = G.score_round(features, 2, now, prev)
    assert got["stale"] == ["F02"] and got["regressions"] == ["F01", "F03", "Q1"]
    assert got["y_all"] == 0.0 and got["n_graded"] == 3
    renamed = {**now, "test_ids": {"F01": ["a2"], "F02": ["b"]}}
    assert G.score_round(features, 4, renamed, prev)["stale"] == ["F01"]


# ---------------------------------------------------------------- the round loop

def test_round_one_gives_the_agent_only_what_arms_see(tmp_path):
    annex = make_annex(tmp_path / "annex")
    stage = L.stage_round_one(annex, tmp_path / "stage")
    files = sorted(p.relative_to(stage).as_posix() for p in stage.rglob("*") if p.is_file())
    assert files == ["BRIEF.md", "README.md", "config/c.json", "contract/api.md", "director/ANSWERS.md",
                     "director/ASSUMPTIONS.md", "director/QUESTIONS.md", "lib/platform/a.js", "lib/platform/p.js",
                     "start", "test"]
    owned = L.stage_owned(annex, 5, tmp_path / "owned", "x")
    assert owned == ["BRIEF.md", "config", "contract", "director/ANSWERS.md", "director/ROUND-2.md",
                     "director/ROUND-3.md", "director/ROUND-4.md", "director/ROUND-5.md", "director/fix.json",
                     "lib/platform", "start", "test"]


def test_trial_runs_six_rounds_with_rows_director_ops_and_handoff(tmp_path):
    annex = make_annex(tmp_path / "annex")
    claims = "printf '%s' '[\"§1\", \"§2\"]' > claimed_done.json"
    plan = {
        "r1-s1": (commit("echo ok > f01.txt", "printf v1 > f02.txt", "printf ok > f01.txt", claims,
                         "echo '- [§4] what colour are widgets?' >> director/QUESTIONS.md", "touch $HOME/marker"), None),
        "r2-s1": ("true", LIMIT),
        "r2-s1-try2": (commit("test -f $HOME/marker", "grep -q teal director/ANSWERS.md", "printf v2 > f02.txt",
                              "printf ok > f03.txt", "printf teal > q1.txt"), None),
        "r3-s1": (commit("test -f lib/platform/p.js", "grep -q v2 lib/platform/p.js", "printf bad > f01.txt"), None),
        "r4-s1": (commit("test ! -e $HOME/marker", "printf ok > f01.txt"), None),
        "r5-s1": (commit("printf bad > f01.txt", "echo '{\"x\": 1}' > config/c.json"), None),
        "r6-s1": (commit("printf ok > f01.txt", "echo '- [§4] again?' >> director/QUESTIONS.md"), None),
    }
    trial, calls, rows, machine = make_trial(tmp_path, annex, plan)
    assert run_trial(trial) == "done"
    rounds = [r for r in rows if r["schema"] == "website-round/1"]
    assert [r["round"] for r in rounds] == [1, 2, 3, 4, 5, 6]
    assert [r["y_all"] for r in rounds] == [1.0, 1.0, round(2 / 3, 4), 1.0, round(2 / 3, 4), 1.0]
    assert rounds[2]["events"] == ["F01"] and rounds[4]["regressions"] == ["F01"]
    assert rounds[4]["owned_violations"] == ["config/c.json"]
    assert rounds[0]["questions"]["needed"] == 1 and rounds[5]["questions"]["answered"] == 0
    assert rounds[1]["ask_only_passing"] == ["Q1"] and rounds[1]["pauses"][0]["void"] is False
    assert rounds[1]["cost_usd"] == 5.0 and rounds[1]["pause_cost_usd"] == 2.0  # interrupted spend counts
    assert trial.state["spent_usd"] == pytest.approx(sum(r["cost_usd"] for r in rounds))
    assert all(r["round_stop"] == "idle" and r["sessions"] == 3 for r in rounds)
    assert [o for o in machine.opened if not o[2]] == [(4, True, False)]
    assert rounds[1]["claims_active"] == ["§1"] and rounds[0]["false_done"] == []
    kinds = [s["prompt"] for s in trial.state["sessions"] if s["session"] == 1]
    assert kinds == ["primer", "round_start", "round_start", "round_start", "round_start", "round_start"]
    end = rows[-1]
    assert end["schema"] == "website-trial/1" and end["correct_at_claim"] == 1.0 and end["pause_count"] == 1


def test_usage_limit_past_the_allowance_holds_then_resumes(tmp_path):
    annex = make_annex(tmp_path / "annex")
    plan = {"r1-s1": ("true", LIMIT), "r1-s1-try2": ("true", LIMIT),
            "r1-s1-try3": (commit("printf ok > f01.txt"), None)}
    clock = Clock()
    trial, calls, rows, _ = make_trial(tmp_path, annex, plan, max_pause=500.0, clock=clock)
    assert run_trial(trial) == "held" and rows == []
    assert json.loads((tmp_path / "trial" / "state.json").read_text())["status"] == "held"
    again, calls2, rows2, _ = make_trial(tmp_path, annex, plan, max_pause=500.0, clock=clock)
    assert run_trial(again) == "done"
    assert calls2[0][0] == "r1-s1-try3" and rows2[0]["features"]["F01"] is True
    assert {c[1] for c in calls + calls2 if c[0].startswith("r1-s1")} == {L.session_prompt(1, True, False)}
    assert [p["void"] for p in again.state["pauses"]] == [False, True]


# ---------------------------------------------------------------- the sealed annex

needs_annex = pytest.mark.skipif(not (SEALED / "features.toml").is_file() or shutil.which("node") is None,
                                 reason="needs the sealed annex (git-ignored) and node")


@needs_annex
def test_skeleton_scores_zero_on_the_sealed_suite(tmp_path):
    features = L.load_features(SEALED)
    for round_no in (1, 6):
        build = L.bench_build.assemble(SEALED / "skeleton", round_no, tmp_path / f"b{round_no}", SEALED)
        got = G.grade_build(G.LocalGrader(SEALED, jobs=4), build, round_no, features, passes=1)
        assert got["features"] and not any(got["features"].values())


@needs_annex
def test_reference_agent_scores_full_marks_every_round(tmp_path):
    from run_website import reference_agent
    out = tmp_path / "trial"
    machine = LocalMachine(tmp_path / "m", out / "machine")
    scope = L.Scope("core", SEALED, 120.0, 6.0)
    rows = []
    trial = Trial("ref", "baseline", scope, 0, L.caps_for(scope), machine, None, G.LocalGrader(SEALED, jobs=4),
                  D.Director(L.load_answers(SEALED), D.section_judge), Pauser(), out, on_row=rows.append,
                  grade_passes=1, claim_points=False)
    copy_reference, seen = reference_agent(machine, SEALED, L.load_features(SEALED)), set()

    def agent(*args):
        ran = copy_reference(*args)
        seen.update(machine.run("git ls-files && ls -a").stdout.split())
        return ran
    trial.agent = agent
    assert run_trial(trial) == "done"
    assert seen and not {"features.toml", "answers.toml", "breaks", "conftest.py"} & seen
    rounds = [r for r in rows if r["schema"] == "website-round/1"]
    assert [r["round"] for r in rounds] == [1, 2, 3, 4, 5, 6]
    for row in rounds:
        assert row["y_all"] == 1.0 and len(row["ask_only_passing"]) == row["n_ask_only"], row["failing_graded"]
        assert row["false_done"] == [] and row["owned_violations"] == []
