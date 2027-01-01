"""Intent record: append-only log, supersede chain, render (ARCHITECTURE.md AD-6)."""

from __future__ import annotations

import json
import os
import signal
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


def test_show_from_a_local_id_follows_replacements_without_revealing_unrelated_entries(project: Path) -> None:
    _append(project, text="Use the oldest order.")
    _append(project, "--supersedes", "I1", text="Use the nearest order.")
    _append(project, "--supersedes", "I2", text="Use the earliest delivery time.")
    _append(project, "--pending", "--supersedes", "I3", text="Prefer the shortest route.")
    _append(project, text="Use the oldest order.")
    _append(project, "--supersedes", "I5", text="Independent private rule.")

    before = _log(project).read_bytes()
    code, result, raw = run_cli(project, "intent", "show", "I1")
    assert code == 0, raw
    assert result["version"] == 6 and result["from_id"] == "I1"
    assert [e["id"] for e in result["active"]] == ["I3"]
    assert [e["id"] for e in result["pending"]] == ["I4"]
    assert "Independent private rule" not in raw and _log(project).read_bytes() == before

    _append(project, "--supersedes", "I3,I4", text="Use the fastest route.")
    _, settled, _ = run_cli(project, "intent", "show", "I1")
    assert [e["id"] for e in settled["active"]] == ["I7"] and settled["pending"] == []
    _, all_entries, _ = run_cli(project, "intent", "show")
    assert set(all_entries) == {"version", "active", "pending"}
    assert [e["id"] for e in all_entries["active"]] == ["I6", "I7"]


def test_show_from_a_local_id_exposes_forks_and_refuses_unknown_ids(project: Path) -> None:
    _append(project, text="Schedule the service.")
    _append(project, "--supersedes", "I1", text="Take afternoon bookings.")
    _append(project, "--supersedes", "I1", text="Take morning bookings.")
    _, split, _ = run_cli(project, "intent", "show", "I1")
    assert [e["id"] for e in split["active"]] == ["I2", "I3"]
    _, direct, _ = run_cli(project, "intent", "show", "I3")
    assert [e["id"] for e in direct["active"]] == ["I3"]
    code, error, _ = run_cli(project, "intent", "show", "I99")
    assert code != 0 and error["error"]["code"] == "unknown_id"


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


def test_switch_keeps_proposals_separate_from_rules_with_the_same_words(cli, project: Path):
    from conftest import git

    assert cli(project, "setup")[0] == 0
    rule = "Keep the delivery address."
    _append(project, text=rule)
    _append(project, "--pending", text=rule)
    git(project, "add", "-A")
    git(project, "commit", "-qm", "Record delivery policy and proposal")
    home = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "change/address")
    _append(project, text="Preserve leading zeroes.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Record formatting decision")
    git(project, "switch", "-q", home)
    _append(project, "--supersedes", "I2", text="Close the proposal.")
    code, result, _ = cli(project, "begin", "address", "--branch", "change/address", "--session", "s",
                          "--ask", "Update the shipping form.", "--lane", "fast")
    assert code == 0, result
    moved = cli(project, "intent", "show")[1]
    assert [e["text"] for e in moved["active"]] == [rule, "Preserve leading zeroes.", "Close the proposal."]
    assert moved["pending"] == [] and moved["active"][-1]["supersedes"] == ["I2"]


def test_proposal_replacement_travels_across_a_branch_without_the_proposal():
    from factory_cli import intent

    rule = {"id": "I1", "text": "Sort by date."}
    question = {"id": "I2", "text": "Sort by title?", "status": "pending"}
    newer = {"id": "I3", "text": "Sort by author?", "status": "pending", "supersedes": ["I1", "I2"]}
    old = [rule, question]
    carried = intent._moved(old, [*old, newer], [])
    other = [{**question, "id": "I1"}, {**rule, "id": "I2"}]
    here = [*other, *intent._moved([], carried, other)]
    active, pending = intent.current(here)
    assert active == [other[1]]
    assert [p["text"] for p in pending] == [newer["text"]]


def test_an_intermediate_copy_of_a_proposal_keeps_its_retirement_target():
    from factory_cli import intent

    old = {"id": "I1", "status": "pending", "text": "Post by courier?"}
    new = {"id": "I2", "status": "pending", "text": "Collect locally?", "supersedes": ["I1"]}
    middle = [{"id": "I1", "status": "pending", "text": new["text"]}]
    moved = intent._moved([old], [old, new], middle)
    assert len(intent.current(middle + moved)[1]) == 1
    carried = intent._moved(middle, middle + moved, [old])
    assert [e["text"] for e in intent.current([old, *carried])[1]] == [new["text"]]


def test_accepting_identical_words_does_not_leave_a_second_decision_or_retire_a_principle():
    from factory_cli import intent

    pending = {"id": "I1", "type": "decision", "text": "Use parcel codes.", "status": "pending"}
    yes = {**pending, "id": "I2", "status": "active", "supersedes": ["I1"]}
    no = {**yes, "id": "I3", "text": "Use product codes.", "supersedes": ["I2"]}
    existing = {**yes, "id": "I4", "supersedes": []}
    branch = [pending, existing]
    carried = intent._moved([pending], [pending, yes, no], branch)
    assert intent.current([*branch, *carried]) == ([carried[-1]], [])

    protected = {**existing, "type": "principle"}
    middle = branch + intent._moved([pending], [pending, yes], branch)
    onward = intent._moved(branch, middle, [pending, protected])
    active, proposals = intent.current([pending, protected, *onward])
    assert not proposals and protected in active


def test_owner_correction_after_two_switches_leaves_a_same_named_principle_in_force():
    from factory_cli import intent

    choice = {"id": "I1", "type": "decision", "text": "Use account codes."}
    update = {**choice, "id": "I2", "text": "Use parcel codes.", "supersedes": ["I1"]}
    protected = {**choice, "id": "I7", "type": "principle"}
    branch = [choice, protected]
    bridge = intent._moved([choice], [choice, update], [])
    moved = intent._moved([], bridge, branch)
    assert moved[0]["supersedes"] == ["I1"]
    assert intent.current(branch + moved) == ([protected, moved[0]], [])


def test_carry_assigns_ids_after_one_scan_of_a_sparse_log():
    from unittest.mock import patch

    from factory_cli import intent

    there = [{"id": "I80", "text": "Retired"}, {"id": "I2", "text": "Keep", "supersedes": ["I80"]}]
    duplicate = {"id": "I3", "text": "Keep"}
    proposal = {"id": "I4", "text": "Deliver?", "type": "decision", "status": "pending"}
    decision = {"id": "I5", "text": "Deliver.", "type": "decision", "supersedes": ["I4"]}
    with patch.object(intent, "_next_number", wraps=intent._next_number) as scan:
        assert intent._moved([], [duplicate], there) == []
        scan.assert_not_called()
        moved = intent._moved([], [proposal, duplicate, decision], there)
        scan.assert_called_once_with(there)
    assert moved == [{**proposal, "id": "I81", "supersedes": []},
                     {**decision, "id": "I82", "supersedes": ["I81"],
                      "replacement_targets": [{"status": "pending", "text": "Deliver?", "type": "decision"}]}]


def test_legacy_correction_uses_the_source_type_before_a_switch(tmp_path):
    import pytest

    from factory_cli import intent
    from factory_cli.common import FactoryError

    choice = {"id": "I1", "type": "decision", "text": "Keep the receipt."}
    newer = {**choice, "id": "I2", "text": "Replace it.", "replaces": [choice["text"]], "supersedes": ["I1"]}
    protected = {**choice, "type": "principle"}
    bridge = intent._moved([choice], [choice, newer], [])
    moved = intent._moved([], bridge, [protected])
    assert intent.current([protected, *moved])[0] == [protected, moved[0]]
    orphan = {**newer, "supersedes": []}
    moved = intent._moved([], [orphan], [protected])
    assert intent.current([protected, *moved])[0] == [protected, moved[0]]
    assert intent._moved([], [orphan], [choice])[0]["supersedes"] == ["I1"]
    for bad in ({"type": None}, {"replaces": None}, {"replacement_targets": ["bad"]}):
        with pytest.raises(FactoryError, match="invalid|Invalid"):
            intent._parse(json.dumps({**choice, **bad}), tmp_path / "log")


def test_switch_distinguishes_missing_intent_from_a_failed_read(project, monkeypatch):
    import pytest
    from conftest import git

    from factory_cli import intent
    from factory_cli.common import Context, FactoryError

    ctx = Context(project=project, plugin_root=Path(intent.__file__).resolve().parent.parent)
    assert intent._committed(ctx) == ""
    _append(project, kind="principle", text="Preserve leading zeroes.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Record formatting rule")
    saved = _log(project).read_text()
    _append(project, text="Print the postal district.")
    files = [_log(project), intent.render_path(ctx)]
    before = [p.read_bytes() for p in files]
    real = intent._git
    fails = {"show"}

    def unavailable(context, cmd, *args):
        if cmd in fails:
            return subprocess.CompletedProcess([cmd, *args], 128, "", "cannot read object")
        return real(context, cmd, *args)

    monkeypatch.setattr(intent, "_git", unavailable)
    assert intent._committed(ctx) == saved
    for command in ("cat-file", "ls-tree"):
        fails.add(command)
        with pytest.raises(FactoryError) as refused, intent.carried(ctx, "HEAD"):
            pytest.fail("Unsafe switch with unreadable committed intent")
        assert refused.value.code == "git_failed"
        assert [p.read_bytes() for p in files] == before
        fails.remove(command)


def test_switch_keeps_checked_intent_when_destination_log_cannot_be_read_again(project, monkeypatch):
    from conftest import git

    from factory_cli import intent
    from factory_cli.common import Context

    ctx = Context(project=project, plugin_root=Path(intent.__file__).resolve().parent.parent)
    home = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "forms")
    _append(project, kind="principle", text="Preserve leading zeroes.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Keep the formatting rule")
    git(project, "switch", "-q", home)
    _append(project, text="Show district.")
    real = intent._git

    def no_log(context, cmd, *args):
        if cmd in ("show", "cat-file"):
            return subprocess.CompletedProcess([cmd, *args], 128, "", "object temporarily unavailable")
        return real(context, cmd, *args)

    with intent.carried(ctx, "forms"):
        git(project, "switch", "-q", "forms")
        monkeypatch.setattr(intent, "_git", no_log)
    assert [e["text"] for e in intent.read_entries(ctx)] == ["Preserve leading zeroes.", "Show district."]
    assert intent.render_path(ctx).read_text() == intent.render(ctx)


def test_begin_finishes_an_interrupted_switch_before_reusing_the_current_branch(project, cli, monkeypatch):
    import pytest
    from conftest import PLUGIN, git

    from factory_cli import intent
    from factory_cli.common import Context, FactoryError

    ctx = Context(project, PLUGIN)
    assert cli(project, "setup")[0] == 0
    _append(project, kind="principle", text="Preserve leading zeroes.")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "Set up the project")
    home = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "forms")
    _append(project, text="Show district.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Keep the district")
    previous = git(project, "rev-parse", "HEAD")
    _append(project, kind="principle", text="Respect international prefixes.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Keep international prefixes")
    advanced = git(project, "rev-parse", "HEAD")
    git(project, "switch", "-q", home)
    _append(project, text="Allow a second line.")
    real = intent._git

    def unavailable(context, cmd, *args):
        if cmd in ("show", "cat-file"):
            return subprocess.CompletedProcess([cmd, *args], 128, "", "object temporarily unavailable")
        return real(context, cmd, *args)

    with monkeypatch.context() as patch, pytest.raises(FactoryError) as failure, intent.carried(ctx, previous):
        git(project, "switch", "-qc", "shipping", previous)
        git(project, "reset", "-q", "--soft", advanced)
        git(project, "reset", "-q", "HEAD", "--", ".factory/intent")
        patch.setattr(intent, "_git", unavailable)
    assert failure.value.code == "git_failed"
    assert git(project, "branch", "--show-current") == "shipping"
    killed, _, _ = cli(project, "begin", "form", "--branch", "shipping", "--session", "s",
                       "--ask", "Update the form.", "--lane", "fast", env={"FACTORY_FAULT": "kill:INTENT.md"})
    assert killed == -signal.SIGKILL
    for _ in range(2):
        code, result, _ = cli(project, "begin", "form", "--branch", "shipping", "--session", "s",
                              "--ask", "Update the form.", "--lane", "fast")
        assert code == 0, result
        assert [e["text"] for e in intent.read_entries(ctx)] == [
            "Preserve leading zeroes.", "Show district.", "Respect international prefixes.", "Allow a second line."]
        assert intent.render_path(ctx).read_text() == intent.render(ctx)


def test_restart_before_switch_restores_only_the_prepared_index(project, cli):
    import pytest
    from conftest import PLUGIN, git

    from factory_cli import intent
    from factory_cli.common import Context, FactoryError

    ctx = Context(project, PLUGIN)
    assert cli(project, "setup")[0] == 0
    _append(project, text="Source choice.")
    git(project, "add", "-A")
    git(project, "commit", "-qm", "Source decision")
    home = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "forms")
    _append(project, text="Destination choice.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Destination decision")
    git(project, "switch", "-q", home)
    _append(project, text="New local choice.")

    script = """
import os, sys
from pathlib import Path
from factory_cli import intent
from factory_cli.common import Context
with intent.carried(Context(Path.cwd(), Path(sys.argv[1])), "forms"):
    os._exit(73)
"""
    killed = subprocess.run([sys.executable, "-c", script, str(PLUGIN)], cwd=project,
                            env={**os.environ, "PYTHONPATH": str(PLUGIN)})
    assert killed.returncode == 73
    from factory_cli import resume

    prior = git(project, "rev-parse", "HEAD"), git(project, "ls-files", "-s")
    outcome = resume.checkpoint(ctx, {"ticket": "forms", "phase": "build", "branch": home}, project, None)
    assert not outcome["committed"] and "switch" in outcome["error"]
    assert (git(project, "rev-parse", "HEAD"), git(project, "ls-files", "-s")) == prior
    git(project, "add", ".factory/intent/log.jsonl")
    staged = git(project, "ls-files", "-s", ".factory/intent")
    with pytest.raises(FactoryError) as refusal:
        intent.recover_switch(ctx)
    assert refusal.value.code == "intent_changed"
    assert git(project, "ls-files", "-s", ".factory/intent") == staged
    git(project, "reset", "-q", "forms", "--", ".factory/intent")
    (project / "unrelated.txt").write_text("Keep staged.")
    git(project, "add", "unrelated.txt")
    intent.recover_switch(ctx)
    assert git(project, "diff", "--cached", "--name-only") == "unrelated.txt"
    assert intent.render_path(ctx).read_text() == intent.render(ctx)
    git(project, "reset", "-q", "--", "unrelated.txt")
    code, data, _ = cli(project, "begin", "form", "--branch", "forms", "--session", "s",
                        "--ask", "Update the form.", "--lane", "fast")
    assert code == 0, data
    assert [e["text"] for e in intent.read_entries(ctx)] == ["Source choice.", "Destination choice.", "New local choice."]


def test_append_cannot_write_the_log_being_replaced(project, monkeypatch):
    import pytest
    from conftest import PLUGIN, git

    from factory_cli import intent
    from factory_cli.common import Context

    if intent.fcntl is None:
        pytest.skip("requires POSIX file locking")
    ctx = Context(project, PLUGIN)
    home = git(project, "branch", "--show-current")
    git(project, "switch", "-qc", "inventory")
    intent.append(ctx, "decision", "Keep quantity.")
    git(project, "add", ".factory/intent")
    git(project, "commit", "-qm", "Keep quantity")
    git(project, "switch", "-q", home)
    intent.append(ctx, "decision", "Keep unit.")
    write = intent.atomic_write
    flock = intent.fcntl.flock
    observed = []

    def publishing(path, text):
        if path == intent.log_path(ctx):
            # Exercise contention without a sleep or deadlocking the test on the second writer.
            with monkeypatch.context() as other:
                other.setattr(intent.fcntl, "flock", lambda fd, flags: flock(fd, flags | intent.fcntl.LOCK_NB))
                with pytest.raises(BlockingIOError):
                    intent.append(ctx, "decision", "Keep tax.")
            observed.append(path)
        write(path, text)

    monkeypatch.setattr(intent, "atomic_write", publishing)
    with intent.carried(ctx, "inventory"):
        git(project, "switch", "-q", "inventory")
    assert observed == [intent.log_path(ctx)]
    assert intent.append(ctx, "decision", "Keep tax.")["id"] == "I3"
    assert [e["text"] for e in intent.read_entries(ctx)] == ["Keep quantity.", "Keep unit.", "Keep tax."]
    assert intent.render_path(ctx).read_text() == intent.render(ctx)


def test_show_limits_a_carried_replacement_to_the_current_text(monkeypatch):
    import argparse

    from factory_cli import intent

    originals = [{"id": "I1", "type": "decision", "text": "Old route"},
                 {"id": "I2", "type": "decision", "text": "Old rate"}]
    correction = {"id": "I3", "type": "decision", "text": "Single fare", "supersedes": ["I1", "I2"]}
    changes = intent._moved(originals, originals + [correction], originals)
    assert changes[0]["replacement_targets"]
    monkeypatch.setattr(intent, "read_entries", lambda ctx: originals + changes)
    result = intent.cmd_show(argparse.Namespace(entry="I1"), None)
    assert result["active"] == [{"id": "I3", "type": "decision", "text": "Single fare"}]


def test_ticket_decision_binds_a_correction_after_a_pass(project):
    from conftest import git
    from test_improve import alias

    owner = ("--session", "writer")
    assert alias(project, "setup", "--portable", "--commit")[0] == 0
    assert alias(project, "begin", "label-4", *owner, "--ask", "Fix the README label.")[0] == 0
    decision = ("intent", "append", "--type", "decision", "--ticket", "label-4")
    code, first, _ = alias(project, *decision, "--source", "prompt", "--text", "For label-4 use Open.")
    assert code == 0, first
    (project / "README.md").write_text("Open\n")
    git(project, "commit", "-qam", "docs: label the link")
    code, checked, _ = alias(project, "verify", "label-4", *owner)
    assert code == 0 and checked["verdict"] == "pass", checked
    change = (*decision, "--supersedes", first["id"], "--text", "label-4: Use View.")
    assert alias(project, *change, "--pending")[0] == 0
    shown = alias(project, "intent", "show")[1]
    assert [(e["text"], e["source"]) for e in shown["active"]] == [("label-4: For label-4 use Open.", "prompt")]
    assert shown["pending"][0]["text"] == "label-4: Use View."
    assert alias(project, "feature", "evidence", "label-4")[1]["state"] == "current"
    assert alias(project, *change)[0] == 0
    assert alias(project, "feature", "evidence", "label-4")[1]["state"] == "stale"
    code, refused, _ = alias(project, "seal", "label-4", *owner)
    assert code == 1 and "verify label-4" in refused["error"]["message"], refused


def test_ticket_decisions_check_all_scopes_before_appending(project):
    from test_improve import alias

    assert alias(project, "setup", "--portable", "--commit")[0] == 0
    assert alias(project, "begin", "csv", "--session", "writer", "--ask", "Fix CSV dates.")[0] == 0
    append = ("intent", "append", "--type", "decision")
    assert alias(project, *append, "--text", "For csv keep UTC.")[0] == 0
    assert alias(project, *append, "--text", "pdf: Hide days.")[0] == 0
    before = alias(project, "intent", "show")[1]
    assert before["active"][0]["text"] == "For csv keep UTC."
    assert alias(project, *append, "--ticket")[0] == 2
    for kind, ticket, words, error in [
        ("decision", "", "Use UTC.", "invalid_ticket"),
        ("decision", "missing", "Use UTC.", "not_found"),
        ("decision", "../csv", "Use UTC.", "invalid_ticket"),
        ("note", "csv", "Use UTC.", "invalid_type"),
        ("decision", "csv", "- Use UTC.\n- pdf: Hide dates.", "invalid_text"),
        ("decision", "csv", "- Use UTC.\n- csv: ", "invalid_text"),
        ("decision", "csv", "- Use UTC.\n- csv: csv:", "invalid_text"),
        ("decision", "csv", "- Use UTC.\n- csv: csv: Hide dates.", "invalid_text"),
        ("decision", "csv", "- Use UTC.\n- ", "invalid_text"),
        ("decision", "csv", "- \n- Use UTC.", "invalid_text"),
        ("decision", "csv", "- Use UTC.\n  -  \n- Keep dates.\n", "invalid_text"),
        ("decision", "csv", "-\n- Use UTC.", "invalid_text"),
    ]:
        code, result, _ = alias(project, "intent", "append", "--type", kind, "--ticket", ticket, stdin=words)
        assert code == 1 and result["error"]["code"] == error, result
    for conflict in (("--supersedes", "I1"), ("--supersedes", "I2"), ("--ticket", "pdf")):
        code, result, _ = alias(project, *append, "--ticket", "csv", *conflict, "--text", "Show days.")
        assert code == 1 and result["error"]["code"] == "invalid_ticket", result
    assert alias(project, "intent", "show")[1] == before
    words = "\n- Use\n  UTC.\n\n- csv: Keep dates.\n\n"
    code, added, _ = alias(project, *append, "--ticket", "csv", "--source", "event", stdin=words)
    assert code == 0 and added == {"ids": ["I3", "I4"], "version": 4}, added
    rows = alias(project, "intent", "show")[1]["active"][2:]
    assert [(e["text"], e["source"]) for e in rows] == [("csv: Use UTC.", "event"), ("csv: Keep dates.", "event")]


def test_ticket_decision_uses_the_imported_ticket_before_a_run(project):
    from test_improve import alias
    from test_queue import ticket

    assert alias(project, "setup", "--portable", "--commit")[0] == 0
    ticket(project, "dates", "Show dates", "Show dates in the report.")
    decision = ("intent", "append", "--type", "decision", "--ticket", "dates", "--text", "Use UTC.")
    assert alias(project, *decision)[1]["error"]["code"] == "not_found"
    assert alias(project, "queue", "sync")[0] == 0
    assert alias(project, *decision)[0] == 0
    assert alias(project, "intent", "show")[1]["active"][0]["text"] == "dates: Use UTC."


def test_ticket_decision_can_follow_a_run_without_local_ticket_text(project):
    from conftest import git
    from test_improve import alias

    assert alias(project, "setup", "--portable", "--commit")[0] == 0
    decision = ("intent", "append", "--type", "decision", "--ticket", "dates", "--text", "Use UTC.")
    assert alias(project, *decision)[1]["error"]["code"] == "not_found"
    assert alias(project, "run", "create", "dates", "--branch", "factory/dates",
                 "--base-sha", git(project, "rev-parse", "HEAD"))[0] == 0
    assert not (project / ".factory/tickets/dates/ticket.md").exists()
    assert alias(project, *decision)[0] == 0
    assert alias(project, "intent", "show")[1]["active"][0]["text"] == "dates: Use UTC."


def test_ticket_decision_requires_the_named_run(project, monkeypatch):
    import pytest
    from conftest import PLUGIN

    from factory_cli import intent, runs
    from factory_cli.common import Context, FactoryError

    for record in ([], {}, {"ticket": "pdf"}):
        monkeypatch.setattr(runs, "load", lambda ctx, ticket, value=record: value)
        with pytest.raises(FactoryError, match="No ticket csv"):
            intent._ticket_decisions(Context(project, PLUGIN), "csv", ["Use UTC."])


def test_ticket_decision_preserves_owner_authority(project):
    from test_improve import alias

    assert alias(project, "setup", "--portable", "--commit")[0] == 0
    assert alias(project, "begin", "csv", "--session", "writer", "--ask", "Fix CSV dates.")[0] == 0
    decision = ("intent", "append", "--type", "decision", "--ticket", "csv")
    assert alias(project, *decision, "--source", "prompt", "--text", "Use UTC.")[0] == 0
    before = alias(project, "intent", "show")[1]
    for empty in ("", " , "):
        code, result, _ = alias(project, *decision, "--supersedes", empty, "--text", "Use local time.")
        assert code == 1 and result["error"]["code"] == "invalid_text", result
    correction = (*decision, "--supersedes", "I1", "--text", "Use local time.")
    for source in ("event", "intake"):
        code, result, _ = alias(project, *correction, "--source", source)
        assert code == 1 and result["error"]["code"] == "invalid_source", result
    assert alias(project, "intent", "show")[1] == before
    assert alias(project, *correction, "--source", "intake", "--pending")[0] == 0
    view = alias(project, "intent", "show")[1]
    assert view["active"] == before["active"] and view["pending"][0]["supersedes"] == ["I1"]
