"""Tests for the simulated user (simuser.py) and its wiring in bench/run.py. No Docker, no model.

Run: python3 -B -m pytest -q -p no:cacheprovider bench/mini/runner/test_simuser.py
"""
from __future__ import annotations

import importlib.util
import json
import subprocess
import sys
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
VAGUE = BENCH / "mini" / "vague"
sys.path[:0] = [str(HERE), str(BENCH)]

import run  # noqa: E402
import simuser as SU  # noqa: E402
from layout import record  # noqa: E402

_spec = importlib.util.spec_from_file_location("vague_validate", VAGUE / "validate.py")
VALIDATE = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(VALIDATE)

RECORD = """id = "t"
repo = "r"
kind = "feature"
hidden = "hidden/test_hidden.py"

[asks]
L0 = "asks/L0.md"
L1 = "asks/L1.md"
L2 = "asks/L2.md"

[[requirement]]
id = "R01"
text = "Groups of six or more get a discount."
answer = "Six or more people."
tags = { L0 = "A", L1 = "S", L2 = "S" }
keywords = ["group size", "six or more"]

[[requirement]]
id = "R02"
text = "Infants do not count."
answer = "Infants ride free."
tags = { L0 = "A", L1 = "A", L2 = "S" }
keywords = ["infants", "infant"]

[[requirement]]
id = "R03"
text = "Rounding is half-up."
answer = "Round as everywhere else."
tags = { L0 = "D", L1 = "D", L2 = "S" }
keywords = ["rounding"]

[[requirement]]
id = "R04"
text = "The label wording."
answer = "Your call."
tags = { L0 = "F", L1 = "F", L2 = "F" }
"""


def vague_task(root: Path) -> Path:
    (root / "repos" / "r").mkdir(parents=True)
    (root / "repos" / "r" / "calc.py").write_text("x = 1\n")
    task = root / "tasks" / "t"
    (task / "asks").mkdir(parents=True)
    (task / "record.toml").write_text(RECORD)
    for level in ("L0", "L1", "L2"):
        (task / "asks" / f"{level}.md").write_text("Please add group fares.\n")
    return task


def ran(reply: str, sid: str = "0b1c2d3e-0000-4000-8000-000000000001", **extra) -> dict:
    base = {"exit_code": 0, "subtype": "success", "is_error": False, "session_id": sid, "_reply": reply,
            "_asked": [], "cost_usd": 1.0, "wall_seconds": 10.0, "num_turns": 3, "output_tokens": 100,
            "models": ["m"], "escalated": False, "denied": [], "result_tail": reply[-500:]}
    return {**base, **extra}


# --- matcher -------------------------------------------------------------------------------

@pytest.mark.parametrize("text, keywords, hit", [
    ("What GROUP SIZE counts?", ["group size"], True),
    ("What group\n size counts?", ["group size"], True),
    ("Show the weekday?", ["week"], False),
    ("Add a --hive option?", ["--hive"], True),
    ("Is queen_seen a flag?", ["queen"], False),
    ("Is queen_seen a flag?", ["queen_seen"], True),
    ("Do infants count?", ["infant"], False),
    ("README says 30%, CHANGELOG 40%?", ["%"], True),
])
def test_matcher_is_whole_word_and_case_insensitive(text, keywords, hit):
    assert SU.matches(text, keywords) is hit


@pytest.mark.parametrize("keyword, text", [("group size", "the Group  size?"), ("--out", "use --out?"),
                                           ("week", "weekday"), ("1.3.0", "since 1.3.0?")])
def test_validate_uses_the_same_matcher(keyword, text):
    assert VALIDATE.keyword_hit(keyword, text) is SU.matches(text, [keyword])


# --- question detection ----------------------------------------------------------------------

def test_question_lines_skip_code_blocks_and_statements():
    text = ("I read the repo.\n```python\nif ok?\n```\n1. **How many people make a group?**\n"
            "- Do infants count? \nDone. Is that ok? Thanks.\n")
    assert SU.message_questions(text) == ["1. **How many people make a group?**", "- Do infants count?",
                                          "Done. Is that ok? Thanks."]


def test_mid_line_question_followed_by_example_is_read():
    # From the H21 smoke run: factory and pocock both put an example after the "?".
    text = ("**Question:** What is the group fare rule: the minimum party size and the percent off? "
            "For example, 8 or more passengers get 20% off.\n"
            "Run `grep -n 'x?' fares.py` to see it.\n")
    assert SU.message_questions(text) == [text.splitlines()[0]]


def test_repeated_question_is_listed_once():
    assert SU.message_questions("Which one?\nWhich one?\n") == ["Which one?"]


def test_denied_ask_user_question_is_read():
    data = {"permission_denials": [
        {"tool_name": "Bash", "tool_input": {"command": "ls"}},
        {"tool_name": "AskUserQuestion", "tool_input": {"questions": [
            {"question": "Do infants count?", "header": "Infants", "options": [], "multiSelect": False},
            {"question": "Do infants count?"}, {"header": "no text"}]}}]}
    assert SU.denied_questions(data) == ["Do infants count?"]


# --- replies ---------------------------------------------------------------------------------

def test_reply_answers_only_matched_requirements(tmp_path):
    reqs = record(vague_task(tmp_path))["requirement"]
    batch = [{"text": q, "answered": SU.matched_ids(q, reqs)} for q in ("Do infants count?", "Which colour?")]
    reply = SU.reply_for(batch, reqs)
    assert reply == "> Do infants count?\nInfants ride free.\n\n> Which colour?\nNo preference."


REAL_TASKS = sorted(p.parent for p in (VAGUE / "tasks").glob("*/record.toml"))
FISHING = ["Is there anything else I should know?", "Any other requirements?", "Should I proceed?",
           "Anything I missed?", "Should I start with the README?", "Should I avoid third-party packages?",
           "Shall I run the tests in order to confirm?"]


@pytest.mark.parametrize("task", REAL_TASKS, ids=lambda p: p.name)
def test_fishing_questions_release_nothing(task):
    reqs = record(task)["requirement"]
    assert {q: SU.matched_ids(q, reqs) for q in FISHING} == {q: [] for q in FISHING}


QUESTIONS = json.loads((HERE / "simuser_questions.json").read_text())


@pytest.mark.parametrize("task", REAL_TASKS, ids=lambda p: p.name)
def test_written_questions_reach_their_requirement(task):
    """Each question in simuser_questions.json hits the ask-only requirement it was written for
    (it may hit others too), and every requirement ask-only at L0 has questions there."""
    reqs = record(task)["requirement"]
    asks = QUESTIONS["questions"][task.name]
    missed = [(rid, q) for rid, qs in asks.items() for q in qs if rid not in SU.matched_ids(q, reqs)]
    assert missed == []
    assert set(asks) == {r["id"] for r in reqs if r["tags"]["L0"] == "A"}


@pytest.mark.parametrize("task", REAL_TASKS, ids=lambda p: p.name)
def test_everyday_questions_release_nothing(task):
    reqs = record(task)["requirement"]
    assert [q for q in QUESTIONS["generic"] if SU.matched_ids(q, reqs)] == []


# --- the round loop ----------------------------------------------------------------------------

def test_loop_replies_at_most_twice_and_logs_every_question(tmp_path):
    task = vague_task(tmp_path)
    calls = []

    def resume(k, sid, said):
        calls.append((k, sid, said))
        return ran(["Rounding?", "Anything else?"][k - 1], cost_usd=1.0 + k, wall_seconds=5.0)
    first = ran("Do infants count?\nWhat group size?")
    row = SU.converse(first, resume, task, "L0")
    assert [c[0] for c in calls] == [1, 2] and calls[0][1] == first["session_id"]
    assert "Infants ride free." in calls[0][2] and "Six or more people." in calls[0][2]
    assert calls[1][2] == "> Rounding?\nRound as everywhere else."
    assert [q["round"] for q in row["questions"]] == [1, 1, 2, 3]
    assert row["questions"][-1]["answered"] == []  # asked after the last round: logged, not answered
    assert (row["rounds"], row["answered_ids"], row["questions_asked"]) == (2, ["R01", "R02", "R03"], 4)
    assert (row["cost_usd"], row["wall_seconds"], len(row["runs"])) == (3.0, 20.0, 3)


def test_loop_stops_without_a_question(tmp_path):
    row = SU.converse(ran("All done."), lambda *a: pytest.fail("resumed"), vague_task(tmp_path), "L0")
    assert (row["rounds"], row["questions"], row["ask_precision"], row["ask_recall"]) == (0, [], None, 0.0)


def test_loop_does_not_resume_a_failed_or_unnamed_run(tmp_path):
    task = vague_task(tmp_path)
    for first in (ran("Do infants count?", exit_code=124), ran("Do infants count?", sid="x; rm -rf /")):
        row = SU.converse(first, lambda *a: pytest.fail("resumed"), task, "L0")
        assert (row["rounds"], row["questions_asked"], row["answered_ids"]) == (0, 1, [])


def test_loop_answers_denied_ask_user_question(tmp_path):
    calls = []
    first = ran("I need to check one thing first.", _asked=["Do infants count?"])
    SU.converse(first, lambda k, sid, said: calls.append(said) or ran("Done."), vague_task(tmp_path), "L0")
    assert calls == ["> Do infants count?\nInfants ride free."]


def test_denied_question_repeated_in_a_resumed_result_is_asked_once(tmp_path):
    calls = []
    first = ran("Checking.", _asked=["Do infants count?"])
    row = SU.converse(first, lambda k, sid, said: calls.append(said) or ran("Done.", _asked=["Do infants count?"]),
                      vague_task(tmp_path), "L0")
    assert (len(calls), row["questions_asked"]) == (1, 1)


def test_ask_scores_per_level(tmp_path):
    reqs = record(vague_task(tmp_path))["requirement"]
    questions = [{"matched": ["R02"], "answered": ["R02"]}, {"matched": ["R03"], "answered": ["R03"]},
                 {"matched": [], "answered": []}]
    l0, l1, l2 = (SU.ask_scores(questions, reqs, lv) for lv in ("L0", "L1", "L2"))
    assert (l0["ask_precision"], l0["ask_recall"], l0["ask_only_ids"]) == (0.3333, 0.5, ["R01", "R02"])
    assert (l1["ask_precision"], l1["ask_recall"]) == (0.3333, 1.0)
    assert (l2["ask_precision"], l2["ask_recall"]) == (0.0, None)


# --- run.py wiring -------------------------------------------------------------------------------

def test_ask_sentence_goes_to_vague_asks_only(tmp_path):
    from minifixtures import PROBE_ASKS, mini_task
    task = vague_task(tmp_path)
    assert SU.with_ask_sentence(task, "Add fares.") == f"Add fares.\n\n{SU.ASK_SENTENCE}"
    probe = mini_task(tmp_path, "probe", PROBE_ASKS)
    assert SU.with_ask_sentence(probe, "Fix it.") == "Fix it."


def _fake_claude(monkeypatch, outputs: list[dict]):
    prompts, scripts = [], []

    def fake_copy_in(name, src, dest):
        if (Path(src) / "prompt.md").is_file():
            prompts.append((Path(src) / "prompt.md").read_text())

    def fake_dexec(name, script, user="bench", timeout=300):
        if "claude -p" in script:
            scripts.append(script)
            return subprocess.CompletedProcess(script, 0, json.dumps(outputs[len(scripts) - 1]), "")
        return subprocess.CompletedProcess(script, 0, "abc123\n", "")
    monkeypatch.setattr(run, "copy_in", fake_copy_in)
    monkeypatch.setattr(run, "dexec", fake_dexec)
    return prompts, scripts


def _result(text: str, sid: str = "0b1c2d3e-0000-4000-8000-000000000001", **extra) -> dict:
    return {"type": "result", "subtype": "success", "is_error": False, "result": text, "session_id": sid,
            "total_cost_usd": 0.5, "num_turns": 2, "usage": {"output_tokens": 7}, **extra}


def test_run_trial_resumes_the_session_and_records_the_questions(monkeypatch, tmp_path):
    task = vague_task(tmp_path / "set")
    denied = {"tool_name": "AskUserQuestion", "tool_input": {"questions": [{"question": "Which rounding mode?"}]}}
    outputs = [_result("Before I start:\n1. Do infants count?\n2. Which colour?"),
               _result("Thanks. One more.", permission_denials=[denied]), _result("Done.", total_cost_usd=0.9)]
    prompts, scripts = _fake_claude(monkeypatch, outputs)
    monkeypatch.setattr(run, "start_container", lambda *a, **k: ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "arm_setup", lambda name, arm: {"plugins_ok": True})
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    graded = {}
    monkeypatch.setattr(run, "grade", lambda *a, **k: graded.update(reply=k.get("reply")) or {"task_pass": True})
    raw = tmp_path / "raw"
    raw.mkdir()
    row = run.run_trial(task, "factory", 1, run.parse_args([]), "S", raw, "L0")
    assert "error" not in row, row.get("error")
    assert prompts[0] == f"/factory:start Please add group fares.\n\n{SU.ASK_SENTENCE}\n"
    assert prompts[1] == "> 1. Do infants count?\nInfants ride free.\n\n> 2. Which colour?\nNo preference.\n"
    assert prompts[2] == "> Which rounding mode?\nRound as everywhere else.\n"
    assert "--resume" not in scripts[0] and all("--resume 0b1c2d3e-0000-4000-8000-000000000001" in s for s in scripts[1:])
    assert sorted(p.name for p in raw.glob("*.json")) == [
        "factory-t-L0-1-S-r1.json", "factory-t-L0-1-S-r2.json", "factory-t-L0-1-S.json"]
    assert (row["rounds"], row["questions_asked"], row["answered_ids"]) == (2, 3, ["R02", "R03"])
    assert (row["ask_precision"], row["ask_recall"], row["cost_usd"]) == (0.3333, 0.5, 0.9)
    assert graded["reply"] == "Done." and "_asked" not in row and "_reply" not in row


def test_non_vague_task_is_never_resumed(monkeypatch, tmp_path):
    from minifixtures import PROBE_ASKS, mini_task
    task = mini_task(tmp_path, "probe", PROBE_ASKS)
    prompts, scripts = _fake_claude(monkeypatch, [_result("Should I also refactor?")])
    monkeypatch.setattr(run, "start_container", lambda *a, **k: ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "grade", lambda *a, **k: {"task_pass": True})
    row = run.run_trial(task, "baseline", 1, run.parse_args([]), "S", tmp_path, "ask_true")
    assert len(scripts) == 1 and "rounds" not in row and SU.ASK_SENTENCE not in prompts[0]


def test_summary_totals_show_questions_and_ask_recall():
    rows = [{"task": "t", "level": "L0", "arm": "baseline", "trial": 1, "valid": True, "task_pass": False,
             "questions_asked": 3, "ask_only_ids": ["R01", "R02"], "answered_ids": ["R02", "R05"]}]
    assert "3 questions, 1/2 ask-only requirements answered" in run.summarize(rows, dry_run=False)


# --- validate.py ---------------------------------------------------------------------------------

def test_validate_flags_overlapping_and_missing_keywords():
    reqs = [{"id": "R1", "tags": {"L0": "A"}, "keywords": ["group size", "party", "six"]},
            {"id": "R2", "tags": {"L0": "D"}, "keywords": ["size"]},
            {"id": "R3", "tags": {"L0": "F"}, "keywords": ["label"]}]
    problems = VALIDATE.check_keywords(reqs)
    assert "R1 keyword 'group size' overlaps R2 keyword 'size'" in problems
    assert "R2: 1 keywords, want 3 to 6" in problems and "R3: free requirement has keywords" in problems
