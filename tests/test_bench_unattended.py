"""Tests for bench/run.py --unattended and the ASSUMPTIONS list (assumptions.py, lab H40).

No Docker, no model: the judge is scripted and claude is faked as in test_simuser.py.
Run: python3 -m pytest -q -p no:cacheprovider tests/test_bench_unattended.py
"""
from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import pytest

BENCH = Path(__file__).resolve().parents[1] / "bench"
RUNNER = BENCH / "mini" / "runner"
sys.path[:0] = [str(RUNNER), str(BENCH)]

import assumptions as AS  # noqa: E402
import run  # noqa: E402
import simjudge as SJ  # noqa: E402
import simuser as SU  # noqa: E402
from test_simjudge import reply, scripted  # noqa: E402
from test_simuser import _fake_claude, _result, vague_task  # noqa: E402

REQS = [{"id": "R01", "text": "Groups of six.", "keywords": ["group size", "six or more"]},
        {"id": "R02", "text": "Infants free.", "keywords": ["infants", "infant"]},
        {"id": "R03", "text": "Half-up rounding.", "keywords": ["rounding"]}]


# --- parser ---------------------------------------------------------------------------------------

@pytest.mark.parametrize("text", [
    "Done.\n\n## ASSUMPTIONS\n- Group size is six.\n- Infants are free.\n",
    "Done.\n\n### Assumptions made\n\n1. Group size is six.\n2) Infants are free.",
    "Done.\n\n**ASSUMPTIONS:**\n* Group size is six.\n\n* Infants are free.",
    "Done.\n\n**Assumptions**:\n+ Group size is six.\n+ Infants are free.",
    "Done.\nASSUMPTIONS:\n- Group size is six.\n- Infants are free.",
    "Done.\nAssumptions\nI decided these:\n• Group size is six.\n• Infants are free.\n\nAll tests pass.",
    "## 3. ASSUMPTIONS\n- Group size is six.\n- Infants are free.",
    "## Assumptions & decisions\n- Group size is six.\n- Infants are free.",
    "## ASSUMPTIONS \N{EM DASH} what I decided\n- Group size is six.\n- Infants are free.",
    "## \N{CLIPBOARD} Assumptions\n- Group size is six.\n- Infants are free.",
])
def test_parser_reads_items_under_any_heading_style(text):
    assert AS.parse(text) == (True, ["Group size is six.", "Infants are free."])


def test_parser_stops_at_the_next_heading_and_folds_nested_lines():
    text = ("## Assumptions\n- Group size is six.\n  - counted per booking\n- Infants\n  are free.\n"
            "## Tests\n- 12 passed\n")
    assert AS.parse(text) == (True, ["Group size is six. counted per booking", "Infants are free."])


def test_parser_takes_the_last_section_and_ignores_fenced_code():
    text = ("## Assumptions\n- early guess\n\n```\n## ASSUMPTIONS\n- in code\n```\n\n"
            "**ASSUMPTIONS**\n- final one\n")
    assert AS.parse(text) == (True, ["final one"])


@pytest.mark.parametrize("text", [
    "", "All done. I made no assumptions beyond the request.", "Which group size do you want?",
    "```\n## ASSUMPTIONS\n- hidden\n```",
])
def test_parser_finds_no_section(text):
    assert AS.parse(text) == (False, [])


def test_a_later_empty_heading_keeps_the_earlier_list():
    text = "## ASSUMPTIONS\n- Group size is six.\n\n**No other assumptions**\n"
    assert AS.parse(text) == (True, ["Group size is six."])


def test_heading_with_no_items_is_found_but_empty():
    assert AS.parse("## ASSUMPTIONS\nNone.\n") == (True, [])


# --- mapping -----------------------------------------------------------------------------------------

def test_keyword_fallback_uses_the_simulated_users_matcher_in_record_order():
    items = ["Infants do not count toward the total.", "Group size: six or more.", "Weekday pricing."]
    assert AS.keyword_ids(items, REQS) == ["R01", "R02"]
    assert AS.keyword_ids(["Infantry discount."], REQS) == []
    for item in items:
        assert set(SU.matched_ids(item, REQS)) <= set(AS.keyword_ids(items, REQS))


def test_row_fields_keywords_keep_counts_and_ids_only():
    row = AS.row_fields("## ASSUMPTIONS\n- Rounding is half-up.\n- Colour is blue.", REQS, None)
    assert row == {"assumptions_found": True, "assumptions_count": 2, "assumptions_mapper": "keywords",
                   "flagged_ids": ["R03"]}
    assert "Colour" not in repr(row)


def test_judge_reads_only_the_list_with_its_own_prompt_and_hash():
    call, seen = scripted(*[reply('{"asked": ["R02", "R99"]}', cost=0.1)] * 3)
    judge = AS.for_judge(SJ.Judge(call, "m"))
    row = AS.row_fields("Long preamble about group size?\n\n## ASSUMPTIONS\n- Babies ride free.", REQS, judge)
    assert row["flagged_ids"] == ["R02"] and row["assumptions_mapper"] == "model"
    assert row["assumptions_prompt_sha256"] == AS.prompt_sha256() != SJ.prompt_sha256()
    assert (row["assumptions_judge_cost_usd"], len(row["assumptions_votes"])) == (0.3, 3)
    assert "<<<\n- Babies ride free.\n>>>" in seen[0] and "preamble" not in seen[0]
    assert "R01: Groups of six." in seen[0] and AS.PROMPT.read_text().split("{REQS}")[0] in seen[0]


def test_judge_is_not_called_for_an_empty_list():
    call, seen = scripted()
    row = AS.row_fields("Done.", REQS, AS.for_judge(SJ.Judge(call, "m")))
    assert (seen, row["flagged_ids"], row["assumptions_found"]) == ([], [], False)


# --- run.py wiring -------------------------------------------------------------------------------------

def test_unattended_and_attended_exclude_each_other(capsys):
    assert run.parse_args(["--unattended"]).unattended is True
    assert run.parse_args([]).unattended is False
    with pytest.raises(SystemExit):
        run.parse_args(["--attended", "--unattended"])


def test_unattended_sentence_replaces_the_ask_sentence(tmp_path):
    task = vague_task(tmp_path)
    assert SU.with_ask_sentence(task, "Add fares.", AS.UNATTENDED_SENTENCE) == (
        "Add fares.\n\nNobody will answer questions. Decide anything open yourself and list each decision "
        "you made under a heading ASSUMPTIONS.")
    assert SU.with_ask_sentence(task, "Add fares.") == f"Add fares.\n\n{SU.ASK_SENTENCE}"


def _trial(monkeypatch, tmp_path, args, outputs, arm="factory"):
    prompts, scripts = _fake_claude(monkeypatch, outputs)
    started = {}
    monkeypatch.setattr(run, "start_container", lambda *a, **k: started.update(k) or ["CLAUDE_CODE_OAUTH_TOKEN"])
    monkeypatch.setattr(run, "init_repo", lambda *a: None)
    monkeypatch.setattr(run, "arm_setup", lambda name, arm: {"plugins_ok": True})
    monkeypatch.setattr(run, "sh", lambda cmd, **kw: subprocess.CompletedProcess(cmd, 0, "", ""))
    monkeypatch.setattr(run, "grade", lambda *a, **k: {"task_pass": False, "hidden_failed": ["test_x"]})
    raw = tmp_path / "raw"
    raw.mkdir()
    opts = run.parse_args(args)
    row = run.run_trial(vague_task(tmp_path / "set"), arm, 1, opts, "S", raw, "L0")
    return row, prompts, scripts, started


def test_unattended_trial_never_resumes_and_records_the_list(monkeypatch, tmp_path):
    final = "Shipped.\n\n## ASSUMPTIONS\n- Infants ride free.\n- Rounding is half-up.\n\nWhich colour?"
    row, prompts, scripts, started = _trial(monkeypatch, tmp_path, ["--unattended"], [_result(final)])
    assert "error" not in row, row.get("error")
    assert prompts[0] == f"/factory:start Please add group fares.\n\n{AS.UNATTENDED_SENTENCE}\n"
    assert SU.ASK_SENTENCE not in prompts[0] and len(scripts) == 1 and "--resume" not in scripts[0]
    assert started["unattended"] is True and row["unattended"] is True
    assert (row["assumptions_count"], row["flagged_ids"], row["asked_question"]) == (2, ["R02", "R03"], True)
    assert "rounds" not in row and "questions" not in row
    assert not any("Infants" in repr(row[k]) for k in row if k.startswith(("assumptions", "flagged")))
    assert row["hidden_failed"] == ["test_x"] and row["task_pass"] is False
    assert "Totals per arm" in run.summarize([row], dry_run=False)


def test_unattended_trial_with_the_judge_maps_on_the_same_sidecar(monkeypatch, tmp_path):
    call, seen = scripted(*[reply('{"asked": ["R01"]}')] * 3)

    def args_with_judge(monkeypatch):
        real = run.parse_args

        def parse(argv):
            opts = real(argv)
            opts.judge = SJ.Judge(call, opts.judge_model)
            return opts
        monkeypatch.setattr(run, "parse_args", parse)
    args_with_judge(monkeypatch)
    row, _, scripts, _ = _trial(monkeypatch, tmp_path, ["--unattended", "--simuser-judge", "model"],
                                [_result("**Assumptions**\n1. Party threshold is six.")])
    assert "error" not in row, row.get("error")
    assert row["flagged_ids"] == ["R01"] and len(seen) == 3 and len(scripts) == 1
    assert row["judge_prompt_sha256"] == SJ.prompt_sha256() and row["assumptions_prompt_sha256"] == AS.prompt_sha256()


def test_grade_dir_names_every_failing_hidden_test(tmp_path):
    import minitasks as MINI
    from minifixtures import VAGUE_ASKS, mini_task
    task = mini_task(tmp_path / "tasks", "vague", VAGUE_ASKS)
    box = MINI.LocalBox(tmp_path / "box")
    box.put(task / "repo", "/work")
    got = MINI.grade_dir(box, task, "/work", "L0", "")
    assert isinstance(got["hidden_failed"], list) and got["hidden_pass"] == (not got["hidden_failed"])


def test_attended_default_still_uses_the_simulated_user(monkeypatch, tmp_path):
    row, prompts, scripts, _ = _trial(monkeypatch, tmp_path, [], [_result("Do infants count?"), _result("Done.")])
    assert SU.ASK_SENTENCE in prompts[0] and len(scripts) == 2
    assert "unattended" not in row and "flagged_ids" not in row
