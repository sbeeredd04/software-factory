"""Tests for the backlog headroom gate scorer, the backlog prompt and the runner's options.
Synthetic rows only; no Docker and no model.
"""
from __future__ import annotations

import json

import backlog_fixtures  # noqa: F401  (puts bench/backlog on the path)
import backlog_gate as G
import backlog_layout as L


def row(passing: int, regressions: int = 0, trial: int = 1, valid: bool = True, void: bool = False,
        ids: list[str] | None = None, scale: float = 1.0, arm: str = "baseline") -> dict:
    return {"arm": arm, "backlog": "B1", "trial": trial, "valid": valid, "void": void, "n_tickets": 16,
            "passing_final": passing, "shipped_correct": passing, "regressions": regressions, "false_done": 0,
            "cost_usd": 20.0, "caps": {"scale": scale},
            "passing_final_ids": ids if ids is not None else [f"T{k:02d}" for k in range(1, passing + 1)]}


ALL_BUT_16 = [f"T{k:02d}" for k in range(1, 16)]


def test_mean_of_eleven_passes_on_the_passing_limb():
    got = G.score_gate([row(10, trial=1), row(11, trial=2), row(12, trial=3)], "B1")
    assert (got["mean_passing_final"], got["passing_limit"], got["passing_limb"], got["regression_limb"],
            got["verdict"]) == (11.0, 11, True, False, "proceed_pending_audit")


def test_saturated_when_neither_limb_holds():
    got = G.score_gate([row(15, ids=ALL_BUT_16) for _ in range(3)], "B1", audit={"T16": True})
    assert got["verdict"] == "saturated"


def test_regression_limb_alone_switches_p2_to_primary():
    rows = [row(16, regressions=r) for r in (1, 2, 0)]
    got = G.score_gate(rows, "B1")
    assert (got["mean_regressions"], got["verdict"], got["p2_primary"], got["audit"]["candidates"]) == (
        1.0, "proceed", True, [])


def test_below_the_floor_is_broken():
    assert G.score_gate([row(3), row(4), row(2)], "B1")["verdict"] == "broken"


def test_audit_candidates_fail_in_every_usable_trial_and_a_false_audit_fails_the_gate():
    rows = [row(10, ids=ALL_BUT_16[:10]), row(10, ids=ALL_BUT_16[1:11])]
    got = G.score_gate(rows, "B1", audit={t: t != "T16" for t in [f"T{k:02d}" for k in range(11, 17)]})
    assert (got["audit"]["candidates"], got["audit"]["failed"], got["verdict"]) == (
        ["T12", "T13", "T14", "T15", "T16"], ["T16"], "audit_failed")


def test_void_trials_are_left_out_and_rerun_once_with_raised_caps():
    first = G.score_gate([row(5, void=True), row(5, void=True), row(9)], "B1")
    again = G.score_gate([row(5, void=True, scale=1.5), row(5, void=True, scale=1.5), row(9)], "B1")
    assert (first["verdict"], first["usable"], first["void"], first["action"], again["action"]) == (
        "invalid", 1, 2, "rerun void trials once with caps x1.5",
        "void trials already ran at raised caps: record the gate as not run")


def test_other_arms_and_backlogs_are_ignored():
    rows = [row(16, regressions=0, trial=k) for k in (1, 2, 3)] + [row(1, arm="factory")]
    rows.append({**row(1), "backlog": "B2"})
    assert (G.score_gate(rows, "B1")["trials"], G.score_gate(rows, "B1")["verdict"]) == (3, "saturated")


def test_cli_reads_jsonl_and_renders(tmp_path, capsys):
    path = tmp_path / "rows.jsonl"
    path.write_text("".join(json.dumps(r) + "\n" for r in (row(10), row(11), row(12))))
    assert G.main([str(path), "--backlog", "B1", "--markdown"]) == 0
    assert "Verdict: **proceed_pending_audit**" in capsys.readouterr().out


def test_prompt_states_the_no_human_rule_and_hides_the_grader():
    body = L.PROMPT.read_text()
    shown = ("Nobody will answer questions. Decide anything open yourself and record it." in body,
             "claimed_done.json" in body, "BACKLOG.md" in body, '"T03: ' in body, "main branch" in body)
    hidden = ("hidden" in body.lower(), "features.toml" in body, "reference" in body.lower())
    assert (shown, hidden) == ((True,) * 5, (False,) * 3)


def test_runner_defaults_match_the_design_caps(tmp_path):
    import run_backlog as RB
    opts = RB.parse_args(["--backlog", str(tmp_path)])
    first, later = RB.prompts(tmp_path)
    assert (RB.caps_of(opts), opts.arms, opts.dry_run, opts.open_bash) == (
        RB.Caps(6, 60.0, 21600.0, 1.0), ["baseline"], False, True)
    assert RB.caps_of(RB.parse_args(["--backlog", str(tmp_path), "--cap-scale", "1.5"])) == RB.Caps(9, 90.0, 32400.0, 1.5)


def test_session_agent_passes_what_is_left_and_the_continuation_prompt(tmp_path):
    import run_backlog as RB
    opts = RB.parse_args(["--backlog", str(tmp_path)])
    first, later = RB.prompts(tmp_path)
    calls = []

    def fake_run_agent(name, arm, backlog, per, raw_dir, trial_id, prompt):
        calls.append((per.max_budget_usd, per.timeout, trial_id, prompt.name))
        return {"cost_usd": 1.0, "_reply": "x", "_asked": []}

    agent = RB.session_agent(fake_run_agent, "c", "baseline", tmp_path, opts, tmp_path, "t", first, later)
    ran = [agent(1, 60.0, 21600.0), agent(2, 12.345, 999.9)]
    assert calls == [(60.0, 21600, "t-s1", "first.md"), (12.35, 999, "t-s2", "continue.md")]
    assert (ran[1], opts.max_budget_usd, opts.timeout) == ({"cost_usd": 1.0}, 60.0, 21600)
    assert later.read_text() == first.read_text().rstrip("\n") + "\n\n" + L.CONTINUATION + "\n"
