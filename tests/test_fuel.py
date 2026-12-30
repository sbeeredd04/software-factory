"""Fuel caps (DE11, D5): turns and estimated USD per run and per UTC day, charged at Stop.

Hook inputs carry no cost (hooks reference, Stop input), so the Stop hook reads the session
transcript's assistant usage since its last read and prices it at list price: an estimate.
"""

from __future__ import annotations

import json
from pathlib import Path

from test_authority import UNATTENDED, grant
from test_land import integration, record, start

HOST = "h-1"
DAY = {"FACTORY_NOW": "2026-12-14T10:00:00Z"}
ROOMY = "[authority]\nspend_cap_run_usd = 1000.0\nspend_cap_day_usd = 1000.0\n"
ENV = {**UNATTENDED, **DAY, "CLAUDE_CODE_SESSION_ID": HOST}


def entry(mid: str, model: str = "claude-opus-5-5", out: int = 1_000_000, cached: int = 0) -> dict:
    usage = {"input_tokens": 1_000_000, "output_tokens": out, "cache_read_input_tokens": cached,
             "cache_creation_input_tokens": 0}
    return {"type": "assistant", "message": {"id": mid, "model": model, "usage": usage}}


def claimed(cli, project: Path) -> Path:
    integration(cli, project)
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=ENV)
    assert code == 0, data
    return lane


def stop(cli, lane: Path, transcript: Path, lines: list[dict]) -> dict | None:
    with transcript.open("a", encoding="utf-8") as handle:
        handle.writelines(json.dumps(line) + "\n" for line in lines)
    event = {"session_id": HOST, "cwd": str(lane), "transcript_path": str(transcript), "stop_hook_active": False}
    code, data, _ = cli(lane, "stop", stdin=json.dumps(event), env=ENV)
    assert code == 0, data
    return data


def fuel(cli, project: Path) -> dict:
    code, data, _ = cli(project, "fuel", "show", env=DAY)
    assert code == 0, data
    return data


def test_stop_charges_each_message_once_at_list_price(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    log = tmp_path / "t.jsonl"
    stop(cli, lane, log, [entry("m1"), entry("m1"), {"type": "user", "message": {"content": "hi"}}])
    stop(cli, lane, log, [entry("m2", "claude-sonnet-5-5")])
    stop(cli, lane, log, [])
    data = fuel(cli, project)
    assert data["runs"]["t1"] == {"turns": 3, "usd": 36.0}, data  # opus 4+20, sonnet 2+10
    assert data["days"]["2026-12-14"] == {"turns": 3, "usd": 36.0}, data
    assert data["estimate"] is True and data["caps"]["run_usd"] == 1000.0, data


def test_the_default_caps_are_ten_and_fifty_usd(cli, project):
    caps = fuel(cli, project)["caps"]
    assert (caps["run_usd"], caps["day_usd"]) == (10.0, 50.0), caps


def test_an_unknown_model_is_priced_at_the_highest_rate(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1", "some-new-model")])
    assert fuel(cli, project)["runs"]["t1"]["usd"] == 48.0  # fable 5.2: 8 + 40


def test_a_run_over_its_usd_cap_parks_and_cannot_be_claimed(cli, project, tmp_path):
    lane = claimed(cli, project)
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1")])
    rec = record(project, "t1")
    assert rec["phase"] == "parked" and "fuel" in (rec["question"] or "").lower(), rec
    assert cli(lane, "run", "release", "t1", "--session", "t1", env=ENV)[0] == 0
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=ENV)
    assert code == 1 and data["error"]["code"] == "fuel_exhausted", data


def test_the_turn_cap_parks_a_run_too(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, "[authority]\nturn_cap_run = 2\n")
    stop(cli, lane, tmp_path / "t.jsonl", [])
    assert record(project, "t1")["phase"] != "parked"
    stop(cli, lane, tmp_path / "t.jsonl", [])
    assert record(project, "t1")["phase"] == "parked"


def test_the_daily_cap_stops_next_and_claims_unattended_only(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, "[authority]\nspend_cap_run_usd = 1000.0\nspend_cap_day_usd = 5.0\n")
    stop(cli, lane, tmp_path / "t.jsonl", [entry("m1", "claude-haiku-5-5", out=0)])
    assert stop(cli, lane, tmp_path / "t.jsonl", [entry("m2")]) is None  # over the day: the stop is allowed
    nxt = cli(project, "next", env=ENV)[1]
    assert nxt["ticket"] is None and "fuel" in nxt["reason"], nxt
    code, data, _ = cli(lane, "run", "claim", "t1", "--session", "t1", env=ENV)
    assert code == 1 and data["error"]["code"] == "fuel_exhausted", data
    assert cli(project, "next", "--session", "t1", env=DAY)[1]["ticket"] == "t1"
    later = {**ENV, "FACTORY_NOW": "2026-12-15T10:00:00Z"}
    assert cli(project, "next", "--session", "t1", env=later)[1]["ticket"] == "t1"


def test_a_message_split_across_two_stops_is_charged_once(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    log = tmp_path / "t.jsonl"
    stop(cli, lane, log, [entry(f"m{n}") for n in range(6)])
    stop(cli, lane, log, [entry("m5"), entry("m6")])  # m5's second line lands after the first Stop
    assert fuel(cli, project)["runs"]["t1"]["usd"] == 7 * 24.0


def test_subagent_transcripts_are_charged_too_each_once(cli, project, tmp_path):
    lane = claimed(cli, project)
    grant(project, ROOMY)
    main = tmp_path / "sess.jsonl"
    sub = tmp_path / "sess" / "subagents" / "agent-a1.jsonl"
    sub.parent.mkdir(parents=True)
    sub.write_text(json.dumps(entry("s1")) + "\n", encoding="utf-8")
    stop(cli, lane, main, [entry("m1")])
    stop(cli, lane, main, [])
    assert fuel(cli, project)["runs"]["t1"]["usd"] == 48.0  # main 24 + subagent 24, each once


def session(tmp_path: Path, name: str, subagents: int = 0) -> Path:
    main = tmp_path / f"{name}.jsonl"
    main.write_text(json.dumps(entry(f"{name}_main")) + "\n", encoding="utf-8")
    folder = tmp_path / name / "subagents"
    folder.mkdir(parents=True)
    for n in range(subagents):
        (folder / f"agent-{n}.jsonl").write_text(json.dumps(entry(f"{name}_sub{n}")) + "\n", encoding="utf-8")
    return main


def in_process(project: Path, monkeypatch):
    from factory_cli.common import Context

    monkeypatch.setenv("FACTORY_NOW", DAY["FACTORY_NOW"])
    (project / ".factory").mkdir(exist_ok=True)
    return Context(project=project, plugin_root=Path("."))


def test_another_session_stopping_does_not_cost_a_busy_session_its_offsets(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    busy, other = session(tmp_path, "a", 60), session(tmp_path, "b")
    fuel.charge(ctx, {"session_id": "a", "transcript_path": str(busy)}, [])
    fuel.charge(ctx, {"session_id": "b", "transcript_path": str(other)}, [])
    spent = fuel.ledger(ctx)["days"]["2026-12-14"]["usd"]
    fuel.charge(ctx, {"session_id": "a", "transcript_path": str(busy)}, [])
    assert fuel.ledger(ctx)["days"]["2026-12-14"]["usd"] == spent


def test_offsets_expire_after_a_week_and_settle_drops_ids(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    old = session(tmp_path, "old")
    fuel.charge(ctx, {"session_id": "old", "transcript_path": str(old)}, [])
    monkeypatch.setenv("FACTORY_NOW", "2026-12-22T10:00:00Z")
    new = session(tmp_path, "new")
    fuel.charge(ctx, {"session_id": "new", "transcript_path": str(new)}, [])
    kept = fuel.ledger(ctx)["transcripts"]
    assert list(kept) == ["new"], list(kept)
    assert fuel.settle(ctx, "new", 1.0)
    group = fuel.ledger(ctx)["transcripts"]["new"]
    assert group["settled"] is True and ":" not in group["files"]["."], group


def test_unsettled_sessions_of_the_week_are_kept_over_the_file_cap(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    monkeypatch.setattr(fuel, "KEEP_FILES", 5)
    for n in range(8):
        fuel.charge(ctx, {"session_id": f"s{n}", "transcript_path": str(session(tmp_path, f"s{n}"))}, [])
    assert len(fuel.ledger(ctx)["transcripts"]) == 8


def test_a_session_over_the_file_cap_is_never_pruned_in_part(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    monkeypatch.setattr(fuel, "KEEP_FILES", 50)
    busy, other = session(tmp_path, "a", 60), session(tmp_path, "b")
    for name, main in (("a", busy), ("b", other), ("a", busy), ("b", other)):
        fuel.charge(ctx, {"session_id": name, "transcript_path": str(main)}, [])
    assert fuel.ledger(ctx)["days"]["2026-12-14"]["usd"] == 62 * 24.0  # each transcript's one message, once


def test_over_the_file_cap_settled_sessions_go_first_and_whole(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    monkeypatch.setattr(fuel, "KEEP_FILES", 4)
    for hour, name in (("10", "u"), ("11", "s"), ("12", "c")):
        monkeypatch.setenv("FACTORY_NOW", f"2026-12-14T{hour}:00:00Z")
        fuel.charge(ctx, {"session_id": name, "transcript_path": str(session(tmp_path, name, 2))}, [])
        if name == "s":
            fuel.settle(ctx, "s", 1.0)
    sessions = set(fuel.ledger(ctx)["transcripts"])
    assert sessions == {"u", "c"}, sessions


def test_a_settled_session_that_stops_again_is_still_dropped_first(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    monkeypatch.setattr(fuel, "KEEP_FILES", 4)
    late = session(tmp_path, "s", 2)
    for hour, name in (("10", "u"), ("11", "s")):
        monkeypatch.setenv("FACTORY_NOW", f"2026-12-14T{hour}:00:00Z")
        fuel.charge(ctx, {"session_id": name, "transcript_path": str(late if name == "s" else session(tmp_path, name, 2))}, [])
    fuel.settle(ctx, "s", 1.0)
    (tmp_path / "s" / "subagents" / "agent-9.jsonl").write_text(json.dumps(entry("s_sub9")) + "\n", encoding="utf-8")
    fuel.charge(ctx, {"session_id": "s", "transcript_path": str(late)}, [])
    monkeypatch.setenv("FACTORY_NOW", "2026-12-14T12:00:00Z")
    fuel.charge(ctx, {"session_id": "c", "transcript_path": str(session(tmp_path, "c", 2))}, [])
    sessions = set(fuel.ledger(ctx)["transcripts"])
    assert sessions == {"u", "c"}, sessions


def test_a_transcript_resumed_under_another_session_id_is_not_charged_again(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    main = session(tmp_path, "a", 2)
    fuel.charge(ctx, {"session_id": "a", "transcript_path": str(main)}, [])
    fuel.charge(ctx, {"session_id": "a2", "transcript_path": str(main)}, [])
    assert fuel.ledger(ctx)["days"]["2026-12-14"]["usd"] == 3 * 24.0


def test_a_week_of_sessions_with_many_subagents_keeps_the_ledger_small(project, tmp_path, monkeypatch):
    from factory_cli import fuel

    ctx = in_process(project, monkeypatch)
    for n in range(15):
        main = tmp_path / f"{n:02d}-0123456789abcdef0123456789abcdef.jsonl"
        main.write_text(json.dumps(entry(f"msg_main{n}")) + "\n", encoding="utf-8")
        folder = main.with_suffix("") / "subagents"
        folder.mkdir(parents=True)
        for k in range(150):
            lines = [json.dumps(entry(f"msg_01{n:03d}{k:04d}{j:04d}abcdefghijklmnopqr")) for j in range(5)]
            (folder / f"agent-a{k:016x}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
        fuel.charge(ctx, {"session_id": f"0123456789abcdef-{n:02d}", "transcript_path": str(main)}, [])
    assert ctx.state.joinpath(*fuel.LEDGER).stat().st_size < 200_000


def test_one_session_with_many_subagents_keeps_a_small_ledger(project, tmp_path, monkeypatch):
    from factory_cli import fuel
    from factory_cli.common import Context

    monkeypatch.setenv("FACTORY_NOW", DAY["FACTORY_NOW"])
    ctx = Context(project=project, plugin_root=Path("."))
    (project / ".factory").mkdir(exist_ok=True)
    main = tmp_path / "big.jsonl"
    main.write_text(json.dumps(entry("msg_main")) + "\n", encoding="utf-8")
    folder = tmp_path / "big" / "subagents"
    folder.mkdir(parents=True)
    for n in range(150):
        lines = [json.dumps(entry(f"msg_01{n:04d}{k:04d}abcdefghijklmnopqr")) for k in range(250)]
        (folder / f"agent-{n}.jsonl").write_text("\n".join(lines) + "\n", encoding="utf-8")
    fuel.charge(ctx, {"session_id": "big", "transcript_path": str(main)}, [])
    size = ctx.state.joinpath(*fuel.LEDGER).stat().st_size
    assert size < 100_000, size
