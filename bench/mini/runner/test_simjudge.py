"""Tests for the simulated user's model judge (simjudge.py) and its wiring. No Docker, no model.

Run: python3 -B -m pytest -q -p no:cacheprovider bench/mini/runner/test_simjudge.py
"""
from __future__ import annotations

import json
import subprocess
import sys
from contextlib import ExitStack
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
LAB = BENCH.parent / "docs/research/factory-v2/lab/experiments/asking/h32"
sys.path[:0] = [str(HERE), str(BENCH)]

import run  # noqa: E402
import simjudge as SJ  # noqa: E402
import simuser as SU  # noqa: E402
from dockerbox import BenchError  # noqa: E402
from layout import record  # noqa: E402
from test_simuser import _fake_claude, _result, ran, vague_task  # noqa: E402

REQS = [{"id": "R01", "text": "Groups of six.", "answer": "Six or more.", "keywords": ["group"]},
        {"id": "R02", "text": "Infants free.", "answer": "Infants ride free.", "keywords": ["infant"]}]


def reply(text: str, cost: float = 0.01, code: int = 0, **extra) -> subprocess.CompletedProcess:
    body = json.dumps({"type": "result", "result": text, "total_cost_usd": cost, "is_error": False, **extra})
    return subprocess.CompletedProcess(["claude"], code, body, "")


def scripted(*replies):
    seen, queue = [], list(replies)

    def call(prompt):
        seen.append(prompt)
        item = queue.pop(0)
        if isinstance(item, Exception):
            raise item
        return item
    return call, seen


# --- prompt and parsing ----------------------------------------------------------------------

def test_prompt_is_the_validated_v2_verbatim():
    assert SJ.PROMPT.read_bytes() == (LAB / "prompt_v2.txt").read_bytes()


def test_prompt_lists_id_and_text_only():
    prompt = SJ.build_prompt(SJ.PROMPT.read_text(), REQS, "Do infants count?")
    assert "R01: Groups of six.\nR02: Infants free." in prompt and "<<<\nDo infants count?\n>>>" in prompt
    assert "Infants ride free." not in prompt and "infant\"" not in prompt and "{MSG}" not in prompt


@pytest.mark.parametrize("text, asked", [
    ('{"asked": ["R01"]}', ["R01"]),
    ('{"asked": ["R01", "R02"]}\nWait, R02 is not asked.\n{"asked": ["R01"]}', ["R01"]),
    ('Here: {"asked": []} done', []),
    ('{"asked": ["R01"]} then {"note": 1}', ["R01"]),
    ('no json here', None),
    ('{"asked": "R01"}', None),
    ('{"asked": [', None),
    ('{"asked": ["R01"]} then {"asked": "R02"}', None),
])
def test_parse_takes_the_last_asked_object(text, asked):
    obj = SJ.parse_last_json(text)
    assert (obj["asked"] if obj else None) == asked


def test_parse_call_drops_unknown_ids_and_reads_cost():
    assert SJ.parse_call(reply('{"asked": ["R02", "R99"]}', cost=0.5).stdout, {"R01", "R02"}) == (["R02"], 0.5)
    assert SJ.parse_call("not json", {"R01"}) == (None, 0.0)
    assert SJ.parse_call("warning: x\n" + reply('{"asked": ["R01"]}').stdout, {"R01"})[0] == ["R01"]
    assert SJ.parse_call(reply('{"asked": []}', is_error=True).stdout, {"R01"})[0] is None


def test_render_message_appends_denied_questions_in_one_block():
    assert SJ.render_message("Hi?", []) == "Hi?"
    assert SJ.render_message("Hi.", ["A?", "B?"]) == f"Hi.\n\n{SJ.DENIED_HEADER}\n- A?\n- B?"
    assert SJ.render_message("", ["A?"]) == f"{SJ.DENIED_HEADER}\n- A?"


# --- votes -----------------------------------------------------------------------------------

def test_majority_needs_two_votes():
    assert SJ.majority([["R01", "R02"], ["R01"], None]) == ["R01"]
    assert SJ.majority([["R01"], ["R02"], []]) == []


def test_three_calls_majority_and_cost():
    call, seen = scripted(reply('{"asked": ["R01", "R02"]}'), reply('{"asked": ["R01"]}'), reply('{"asked": ["R02", "R01"]}'))
    out = SJ.Judge(call)(REQS, "msg")
    assert out == {"asked": ["R01", "R02"], "votes": [["R01", "R02"], ["R01"], ["R01", "R02"]], "cost": 0.03}
    assert len(set(seen)) == 1 and len(seen) == 3


def test_unparsable_call_is_retried_and_its_cost_counted():
    call, seen = scripted(reply("I think R01."), reply('{"asked": ["R01"]}'),
                          subprocess.TimeoutExpired("claude", 1), reply('{"asked": ["R01"]}'), reply('{"asked": []}'))
    out = SJ.Judge(call)(REQS, "msg")
    assert (len(seen), out["votes"], out["asked"], out["cost"]) == (5, [["R01"], ["R01"], []], ["R01"], 0.04)


def test_two_valid_votes_are_enough():
    bad = [reply("nope")] * SJ.ATTEMPTS
    call, _ = scripted(reply('{"asked": ["R01"]}'), *bad, reply('{"asked": ["R01"]}'))
    assert SJ.Judge(call)(REQS, "msg")["votes"] == [["R01"], None, ["R01"]]


def test_fewer_than_two_valid_votes_raises():
    bad = [reply("nope")] * SJ.ATTEMPTS
    call, _ = scripted(reply('{"asked": ["R01"]}'), *bad, *[reply('{"asked": []}', code=1)] * SJ.ATTEMPTS)
    with pytest.raises(BenchError, match="last failure: exit 1"):
        SJ.Judge(call)(REQS, "msg")


def test_offline_replay_matches_the_lab_majority():
    rows = SJ.replay([LAB / f"out-h34-{k}.jsonl" for k in (1, 2, 3)])
    lab = [json.loads(line) for line in (LAB / "out-h34-A.jsonl").read_text().splitlines()]
    assert [(r["id"], r["asked"]) for r in rows] == [(r["id"], r["asked"]) for r in lab]


# --- the round loop with a judge ---------------------------------------------------------------

def fake_judge(*asked_per_round):
    calls, queue = [], list(asked_per_round)

    def judge(reqs, message):
        calls.append(message)
        ids = queue.pop(0)
        return {"asked": ids, "votes": [ids, ids, None], "cost": 0.02}
    return judge, calls


def test_judge_reply_quotes_the_questions_and_answers_each_judged_requirement_once(tmp_path):
    task = vague_task(tmp_path)
    judge, seen = fake_judge(["R02", "R01"], [])
    said = []
    first = ran("Two things:\n1. Party threshold?\n2. Babies?", _asked=["Rounding mode?"])
    row = SU.converse(first, lambda k, sid, s: said.append(s) or ran(["Colour?", "Done."][k - 1]), task, "L0", judge)
    assert said == ["> 1. Party threshold?\n> 2. Babies?\n> Rounding mode?\nSix or more people. Infants ride free.",
                    "> Colour?\nNo preference."]
    assert seen[0].endswith(f"\n\n{SJ.DENIED_HEADER}\n- Rounding mode?") and seen[1] == "Colour?"
    assert (row["answered_ids"], row["ask_recall"], row["ask_precision"]) == (["R01", "R02"], 1.0, 1.0)
    assert (row["judge_cost_usd"], len(row["judge_votes"])) == (0.04, 2)


def test_judge_skips_the_last_unanswered_round(tmp_path):
    judge, seen = fake_judge(["R03"], ["R01"])
    row = SU.converse(ran("Rounding?"), lambda k, sid, s: ran("Again?"), vague_task(tmp_path), "L0", judge)
    assert (len(seen), row["rounds"], row["answered_ids"], row["ask_precision"]) == (2, 2, ["R01", "R03"], 0.5)


def test_judged_scores_ignore_keyword_matches(tmp_path):
    reqs = record(vague_task(tmp_path))["requirement"]
    questions = [{"matched": ["R02"], "answered": ["R02"]}]
    assert SU.ask_scores(questions, reqs, "L0", [[]])["answered_ids"] == []
    assert SU.ask_scores(questions, reqs, "L0", [[]])["ask_precision"] is None


# --- run.py wiring -------------------------------------------------------------------------------

def test_keywords_is_the_default_and_adds_only_the_mode():
    opts = run.parse_args([])
    assert (opts.simuser_judge, opts.judge_model) == ("keywords", "claude-sonnet-5-5")
    assert SJ.row_fields(opts) == {"simuser_judge": "keywords"} and SJ.for_trial(opts) is None
    assert SJ.start(ExitStack(), opts, "S") is None


def test_model_without_a_sidecar_never_falls_back():
    with pytest.raises(BenchError):
        SJ.for_trial(run.parse_args(["--simuser-judge", "model"]))


def _trial(monkeypatch, tmp_path, opts, outputs):
    prompts, scripts = _fake_claude(monkeypatch, outputs)
    monkeypatch.setattr(run, "start_container", lambda *a, **k: ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "arm_setup", lambda name, arm: {"plugins_ok": True})
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "grade", lambda *a, **k: {"task_pass": True})
    raw = tmp_path / "raw"
    raw.mkdir()
    return run.run_trial(vague_task(tmp_path / "set"), "baseline", 1, opts, "S", raw, "L0"), prompts


def test_run_trial_with_the_judge_records_its_fields(monkeypatch, tmp_path):
    opts = run.parse_args(["--simuser-judge", "model"])
    call, seen = scripted(*[reply('{"asked": ["R02"]}', cost=0.1)] * 3)
    opts.judge = SJ.Judge(call, opts.judge_model)
    row, prompts = _trial(monkeypatch, tmp_path, opts, [_result("Which colour?"), _result("Done.")])
    assert "error" not in row, row.get("error")
    assert prompts[1] == "> Which colour?\nInfants ride free.\n" and "Which colour?" in seen[0]
    assert (row["simuser_judge"], row["judge_model"], row["judge_prompt_sha256"]) == (
        "model", "claude-sonnet-5-5", SJ.prompt_sha256())
    assert (row["judge_cost_usd"], row["judge_votes"], row["cost_usd"]) == (0.3, [[["R02"]] * 3], 0.5)
    assert row["answered_ids"] == ["R02"]


def test_judge_failure_is_an_error_row_kept_out_of_the_totals(monkeypatch, tmp_path):
    opts = run.parse_args(["--simuser-judge", "model"])
    call, _ = scripted(*[reply("nope")] * (SJ.VOTES * SJ.ATTEMPTS))
    opts.judge = SJ.Judge(call, opts.judge_model)
    row, _ = _trial(monkeypatch, tmp_path, opts, [_result("Which colour?")])
    assert "simuser judge" in row["error"] and row["judge_prompt_sha256"] == SJ.prompt_sha256()
    assert "Totals per arm" in run.summarize([row], dry_run=False) and "task_pass" not in row


def test_run_trial_keywords_row_is_unchanged_but_for_the_mode(monkeypatch, tmp_path):
    row, prompts = _trial(monkeypatch, tmp_path, run.parse_args([]), [_result("Do infants count?"), _result("Done.")])
    assert prompts[1] == "> Do infants count?\nInfants ride free.\n"
    assert row["simuser_judge"] == "keywords" and not any(k.startswith("judge_") for k in row)


# --- the sidecar -------------------------------------------------------------------------------

def test_sidecar_passes_auth_by_name_and_is_removed_on_failure(monkeypatch):
    cmds = []
    monkeypatch.setattr(SJ, "sh", lambda args, **kw: cmds.append(args) or subprocess.CompletedProcess(args, 0, "", ""))
    env = {"CLAUDE_CODE_OAUTH_TOKEN": "secret-value"}
    with pytest.raises(RuntimeError):
        with SJ.Sidecar("img", "S", "m", env=env):
            raise RuntimeError("trial failed")
    assert cmds[0] == ["docker", "run", "-d", "--rm", "--name", "bench-judge-S", "--env", "CLAUDE_CODE_OAUTH_TOKEN",
                       "img", "sleep", "infinity"]
    assert cmds[-1] == ["docker", "rm", "-f", "bench-judge-S"]
    assert not any("secret-value" in part for cmd in cmds for part in cmd)


def test_sidecar_call_sends_the_prompt_on_stdin(monkeypatch):
    got = {}
    monkeypatch.setattr(SJ.subprocess, "run", lambda args, **kw: got.update(args=args, **kw))
    SJ.Sidecar("img", "S", "m", env={}).call("PROMPT TEXT")
    assert got["input"] == "PROMPT TEXT" and "PROMPT TEXT" not in got["args"]
    assert got["args"][:8] == ["docker", "exec", "-i", "-u", "bench", "-w", "/judge", "bench-judge-S"]
    assert got["args"][8:13] == ["timeout", "--kill-after=5", str(SJ.CALL_TIMEOUT), "claude", "-p"]
