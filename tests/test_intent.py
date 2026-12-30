"""Intent record: append-only log, supersede chain, render (ARCHITECTURE.md AD-6)."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

from conftest import CLI, run_cli


def _log(project: Path) -> Path:
    return project / ".factory" / "intent" / "log.jsonl"


def _append(project: Path, *extra: str, kind: str = "decision", text: str = "use sqlite"):
    return run_cli(project, "intent", "append", "--type", kind, "--text", text, *extra)


def test_ids_and_version_increment(project: Path) -> None:
    results = [_append(project, text=f"entry {n}")[1] for n in range(3)]
    assert results == [{"id": "I1", "version": 1}, {"id": "I2", "version": 2}, {"id": "I3", "version": 3}]


def test_entry_shape_matches_spine(project: Path) -> None:
    _append(project, "--source", "intake", "--pending", kind="spec", text="login by email")
    entry = json.loads(_log(project).read_text().splitlines()[0])
    assert entry == {
        "id": "I1", "at": "2026-01-01T00:00:00Z", "type": "spec", "text": "login by email",
        "source": "intake", "supersedes": [], "status": "pending",
    }


def test_supersede_chain_leaves_only_latest_active(project: Path) -> None:
    _append(project, text="use sqlite")
    _append(project, "--supersedes", "I1", text="use postgres")
    _append(project, "--supersedes", "I2", text="use postgres 16")
    code, data, _ = run_cli(project, "intent", "show")
    assert code == 0
    assert (data["version"], [e["id"] for e in data["active"]], data["pending"]) == (3, ["I3"], [])


def test_pending_shown_separately_until_resolved(project: Path) -> None:
    _append(project, text="keep it simple", kind="principle")
    _append(project, "--pending", text="maybe add caching")
    _, before, _ = run_cli(project, "intent", "show")
    assert ([e["id"] for e in before["active"]], [e["id"] for e in before["pending"]]) == (["I1"], ["I2"])
    _append(project, "--supersedes", "I2", text="add caching")
    _, after, _ = run_cli(project, "intent", "show")
    assert ([e["id"] for e in after["active"]], after["pending"]) == (["I1", "I3"], [])


def test_pending_revisions_replace_proposals_until_an_explicit_decision(project: Path) -> None:
    _append(project, text="Keep exports in account order.")
    _append(project, "--pending", "--supersedes", "I1", text="Use dates?")
    _append(project, "--pending", "--supersedes", "I1,I2", text="Use newest first?")
    _, proposal, _ = run_cli(project, "intent", "show")
    assert [e["id"] for e in proposal["active"]] == ["I1"]
    assert [e["id"] for e in proposal["pending"]] == ["I3"]
    _append(project, "--supersedes", "I1,I3", text="Use newest first.")
    _, settled, _ = run_cli(project, "intent", "show")
    assert ([e["id"] for e in settled["active"]], settled["pending"]) == (["I4"], [])


def test_rejected_proposal_preserves_enforcement_and_later_coverage_gap(cli, project: Path, tmp_path: Path) -> None:
    from test_principle_checks import ready

    rule, patch = ready(cli, project, tmp_path)
    assert cli(project, "principle", "prove", rule, "--grep", "print", "--break", str(patch))[1]["proven"]
    _, proposal, _ = _append(project, "--pending", "--supersedes", rule, kind="principle", text="Allow prints?")
    assert [c["principle"] for c in cli(project, "principle", "show")[1]["enforced"]] == [rule]
    _append(project, "--supersedes", proposal["id"], text="Reject the exception.")
    assert [c["principle"] for c in cli(project, "principle", "show")[1]["enforced"]] == [rule]
    _, replacement, _ = _append(project, "--supersedes", rule, kind="principle", text="Print errors only.")
    state = cli(project, "principle", "show")[1]
    assert state["enforced"] == []
    gap, = state["coverage_gaps"]
    assert (gap["principle"], gap["previous"]) == (replacement["id"], [rule])


def test_unknown_supersede_refused_and_log_untouched(project: Path) -> None:
    _append(project)
    before = _log(project).read_bytes()
    code, data, _ = _append(project, "--supersedes", "I1,I9", text="other")
    assert (code, data["error"]["code"], _log(project).read_bytes()) == (1, "unknown_id", before)


def test_bad_type_refused(project: Path) -> None:
    _append(project)
    before = _log(project).read_bytes()
    code, data, _ = _append(project, kind="wish")
    assert (code, data["error"]["code"], _log(project).read_bytes()) == (1, "invalid_type", before)


def test_bad_source_refused(project: Path) -> None:
    _append(project)
    before = _log(project).read_bytes()
    code, data, _ = _append(project, "--source", "rumor")
    assert (code, data["error"]["code"], _log(project).read_bytes()) == (1, "invalid_source", before)


def test_append_never_rewrites_earlier_lines(project: Path) -> None:
    _append(project, text="first")
    before = _log(project).read_bytes()
    _append(project, "--supersedes", "I1", text="second")
    assert _log(project).read_bytes().startswith(before)


def test_render_writes_file_and_is_deterministic(project: Path) -> None:
    _append(project, kind="note", text="a note")
    _append(project, kind="principle", text="small diffs")
    _append(project, "--pending", text="open question")
    code, data, _ = run_cli(project, "intent", "render")
    target = project / ".factory" / "intent" / "INTENT.md"
    first = target.read_text()
    run_cli(project, "intent", "render")
    assert (code, data["version"], Path(data["path"]) == target, target.read_text()) == (0, 3, True, first)


def test_an_appended_entry_is_in_the_file_that_sessions_read(project: Path) -> None:
    run_cli(project, "intent", "append", "--type", "decision", "--text", "Names are matched exactly as typed")
    text = (project / ".factory" / "intent" / "INTENT.md").read_text()
    assert "Names are matched exactly as typed" in text
    run_cli(project, "intent", "render")
    assert (project / ".factory" / "intent" / "INTENT.md").read_text() == text


def test_the_words_can_come_on_standard_input_where_no_shell_reads_them(project: Path) -> None:
    said = "Don't pad: `money()` prints cents,\nalways two digits\n"
    code, data, _ = run_cli(project, "intent", "append", "--type", "decision", "--source", "prompt", stdin=said)
    entry = json.loads(_log(project).read_text().splitlines()[0])
    assert (code, data["id"], entry["text"]) == (0, "I1", "Don't pad: `money()` prints cents, always two digits")


def test_several_answers_in_one_call_are_an_entry_each(project: Path) -> None:
    said = "- cancel: how late is free? Two days before\n- cancel: who gets the oven slot,\n  the next in line? Yes\n\n- shop list: a dash - inside stays\n"
    code, data, _ = run_cli(project, "intent", "append", "--type", "decision", "--source", "prompt", stdin=said)
    texts = [json.loads(line)["text"] for line in _log(project).read_text().splitlines()]
    assert (code, data) == (0, {"ids": ["I1", "I2", "I3"], "version": 3})
    assert texts == ["cancel: how late is free? Two days before", "cancel: who gets the oven slot, the next in line? Yes", "shop list: a dash - inside stays"]


def test_one_line_with_a_dash_is_one_entry_without_it(project: Path) -> None:
    _, data, _ = run_cli(project, "intent", "append", "--type", "decision", stdin="- first come, first served\n")
    assert (data["id"], json.loads(_log(project).read_text())["text"]) == ("I1", "first come, first served")


def test_a_list_that_supersedes_an_entry_writes_nothing(project: Path) -> None:
    _append(project)
    before = _log(project).read_bytes()
    code, data, _ = run_cli(project, "intent", "append", "--type", "decision", "--supersedes", "I1", stdin="- one\n- two\n")
    assert (code, data["error"]["code"], _log(project).read_bytes()) == (1, "invalid_text", before)


def test_no_words_at_all_says_how_to_give_them(project: Path) -> None:
    code, data, _ = run_cli(project, "intent", "append", "--type", "decision", stdin="")
    assert (code, data["error"]["code"], "<<'TEXT'" in data["error"]["message"]) == (1, "invalid_text", True)


def test_render_layout(project: Path) -> None:
    _append(project, kind="note", text="a note")
    _append(project, kind="principle", text="small diffs")
    _append(project, "--pending", text="open question")
    run_cli(project, "intent", "render")
    text = (project / ".factory" / "intent" / "INTENT.md").read_text()
    assert "Generated by `factory intent render`" in text.splitlines()[0]
    assert "Version: 3" in text
    assert text.index("## Principles") < text.index("## Notes") < text.index("## Pending")
    assert "**I3** [pending decision]" in text


def test_render_matches_library_render(project: Path) -> None:
    from factory_cli import intent
    from factory_cli.common import Context

    _append(project, kind="spec", text="line one\nline two")
    run_cli(project, "intent", "render")
    ctx = Context(project=project, plugin_root=Path(intent.__file__).resolve().parent.parent)
    assert (project / ".factory" / "intent" / "INTENT.md").read_text() == intent.render(ctx)


def test_corrupt_line_names_line(project: Path) -> None:
    _append(project)
    with _log(project).open("a") as handle:
        handle.write("{not json\n")
    code, data, _ = run_cli(project, "intent", "show")
    assert (code, data["error"]["code"]) == (1, "corrupt_json")
    assert "line 2" in data["error"]["message"]


def test_corrupt_log_blocks_append(project: Path) -> None:
    _append(project)
    with _log(project).open("a") as handle:
        handle.write("[]\n")
    before = _log(project).read_bytes()
    code, data, _ = _append(project, text="more")
    assert (code, data["error"]["code"], _log(project).read_bytes()) == (1, "corrupt_json", before)


def test_empty_project_show_and_version(project: Path) -> None:
    code, data, _ = run_cli(project, "intent", "show")
    assert (code, data) == (0, {"version": 0, "active": [], "pending": []})


def test_render_returns_version_active_pending_path(project: Path) -> None:
    _append(project, kind="note", text="a note")
    _append(project, "--pending", text="open question")
    code, data, _ = run_cli(project, "intent", "render")
    assert code == 0 and set(data) == {"version", "active", "pending", "path"}
    assert [e["id"] for e in data["active"]] == ["I1"] and [e["id"] for e in data["pending"]] == ["I2"]


def test_concurrent_appends_get_unique_sequential_ids(project: Path) -> None:
    env = {**os.environ, "FACTORY_NOW": "2026-01-01T00:00:00Z"}
    env.pop("CLAUDE_PROJECT_DIR", None)
    procs = [subprocess.Popen(
        [sys.executable, str(CLI), "--project", str(project), "intent", "append",
         "--type", "note", "--text", f"note {n}"],
        stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=env, cwd=project,
    ) for n in range(8)]
    try:
        codes = [(proc.communicate(timeout=60), proc.returncode)[1] for proc in procs]
    finally:
        for proc in procs:
            if proc.poll() is None:
                proc.kill()
                proc.communicate()
    assert codes == [0] * 8
    ids = [json.loads(line)["id"] for line in _log(project).read_text().splitlines()]
    assert ids == [f"I{n}" for n in range(1, 9)]


def test_lesson_entry_appends_and_renders_in_lessons(project: Path) -> None:
    code, data, _ = _append(project, "--source", "event", kind="lesson", text="run the slow suite before verify")
    assert (code, data) == (0, {"id": "I1", "version": 1})
    _append(project, "--source", "developer", kind="lesson", text="ask before renaming public APIs")
    run_cli(project, "intent", "render")
    text = (project / ".factory" / "intent" / "INTENT.md").read_text()
    section = text.split("## Lessons", 1)[1]
    assert "run the slow suite before verify" in section and "ask before renaming public APIs" in section


def test_a_text_pasted_with_a_line_separator_does_not_break_the_log(project: Path) -> None:
    pasted = "Never cap\N{LINE SEPARATOR}what the agent\N{NEXT LINE}decides."
    _append(project, text=pasted)
    code, data, _ = run_cli(project, "intent", "show")
    assert (code, [entry["text"] for entry in data["active"]]) == (0, [pasted])


def test_a_line_may_say_with_null_that_it_replaces_nothing(project: Path) -> None:
    _append(project, text="First.")
    path = _log(project)
    path.write_text(json.dumps({**json.loads(path.read_text(encoding="utf-8")), "supersedes": None}) + "\n", encoding="utf-8")
    code, data, _ = run_cli(project, "intent", "show")
    assert (code, [entry["text"] for entry in data["active"]]) == (0, ["First."])
