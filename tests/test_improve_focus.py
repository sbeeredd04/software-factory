"""A hard handoff should only surface checks the current ticket failed."""

import json

import pytest

from factory_cli import improve
from test_improve import _verdict, alias


def test_ticket_filter_runs_before_ranking_and_example_selection(monkeypatch):
    unrelated = [(f"unrelated-{i}", "fail") for i in range(4)]
    repeated = ("feature receipts", "fail")
    records = [
        {"ticket": ticket, "history": [_verdict("fail", *unrelated, repeated)]}
        for ticket in ("alpha", "beta", "gamma")
    ]
    passed = _verdict("pass", ("feature receipts", "pass"))
    records.extend([
        {"ticket": "delta", "history": [_verdict("fail", *unrelated)]},
        {"ticket": "epsilon", "history": [_verdict("fail", *unrelated)]},
        {"ticket": "good", "history": [passed]},
        {"ticket": "recovered", "history": [_verdict("fail", repeated), passed]},
        {"ticket": "zulu", "history": [_verdict("fail", repeated, ("once", "fail"))]},
    ])
    monkeypatch.setattr(improve.runs, "list_runs", lambda _: records)
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    overall = improve.report(None, brief=True)
    assert overall["repeated_check_count"] == 5
    assert all(row["check"].startswith("unrelated-") for row in overall["recommendations"])
    for focus, peer in (("zulu", "recovered"), ("recovered", "alpha")):
        result = improve.report(None, brief=True, ticket=focus)
        assert result["runs_examined"] == len(records)
        assert result["repeated_check_count"] == 1
        lead, = result["recommendations"]
        assert lead["check"] == "feature receipts"
        assert lead["evidence"]["examples"] == [focus, peer]
        assert lead["evidence"]["failed_tickets"] == 5
        assert lead["evidence"]["comparison"] == "good"
    for focus in ("good", "absent"):
        result = improve.report(None, brief=True, ticket=focus)
        assert result["repeated_check_count"] == 0 and result["recommendations"] == []
    assert improve.report(None, brief=True) == overall


def test_focused_brief_surfaces_an_open_comparison_before_the_cutoff(monkeypatch):
    failure = _verdict("fail", *((name, "fail") for name in ("a", "b", "c", "d", "fixed")))
    retest = _verdict("fail", ("fixed", "pass"), ("a", "fail"), ("b", "fail"), ("c", "fail"))
    passed = _verdict("pass", ("a", "pass"), ("d", "pass"), ("fixed", "pass"))
    passed["detail"]["evidence"][0]["command"] = "different command"
    records = [{"ticket": name, "history": [failure, retest]} for name in ("alpha", "beta")]
    records.append({"ticket": "good", "history": [passed]})
    monkeypatch.setattr(improve.runs, "list_runs", lambda _: records)
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    for brief in (False, True):
        overall = improve.report(None, brief=brief)
        assert [row["check"] for row in overall["recommendations"]] == ["a", "b", "c"]
    result = improve.report(None, brief=True, ticket="alpha")
    assert result["read_only"] and result["repeated_check_count"] == 5
    leads = result["recommendations"]
    assert [row["check"] for row in leads] == ["d", "a", "b"]
    assert leads[0]["evidence"]["comparison"] == "good"
    assert leads[0]["evidence"]["examples"] == ["alpha", "beta"]
    assert leads[1]["evidence"]["comparison"] is None


def test_focus_always_has_another_example(monkeypatch):
    failure = _verdict("fail", ("lint", "fail"))
    records = [{"ticket": ticket, "history": [failure]} for ticket in ("alpha", "beta", "zulu")]
    monkeypatch.setattr(improve.runs, "list_runs", lambda _: records)
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    for ticket, peer in (("alpha", "beta"), ("zulu", "alpha")):
        lead, = improve.report(None, brief=True, ticket=ticket)["recommendations"]
        assert lead["evidence"]["examples"] == [ticket, peer]


@pytest.mark.parametrize("args", [(), ("--trial",)])
def test_ticket_requires_brief(project, args):
    code, data, _ = alias(project, "improve", *args, "--ticket", "t1")
    assert code and data["error"]["code"] == "usage"
    assert "--brief" in data["error"]["message"]
    assert not (project / ".factory").exists()


def test_filtered_brief_is_read_only_and_validates_ticket(project, cli):
    args = ("improve", "--brief", "--ticket")
    result = alias(project, *args, "t1")
    assert result == cli(project, *args, "t1")
    assert result[0] == 0 and result[1]["read_only"] and result[1]["recommendations"] == []
    code, data, _ = cli(project, *args, "../elsewhere")
    assert code and data["error"]["code"] == "invalid_ticket"
    assert not (project / ".factory").exists()


def test_peer_failures_cannot_hide_the_only_open_check_on_resume(monkeypatch):
    old = ("carton", "dispatch", "invoice")
    labels = (*old, "waybill")
    failed = _verdict("fail", *((name, "fail") for name in labels))
    retest = _verdict("fail", *((name, "pass") for name in old), ("waybill", "fail"))
    other = _verdict("fail", *((name, "fail") for name in old))
    history = [failed]
    records = [
        {"ticket": "shipping", "history": history},
        {"ticket": "peer", "history": [failed]},
        {"ticket": "clean", "history": [_verdict("pass", *((name, "pass") for name in labels))]},
        {"ticket": "pack", "history": [other]},
        {"ticket": "manifest", "history": [other]},
    ]
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])

    def brief(ticket=None, check=None):
        return improve.report(None, brief=True, ticket=ticket, check=check, records=records)

    before = brief("shipping")
    history.extend([{"event": "released"}, {"event": "claimed"}, {"event": "job", "detail": {"exit_code": 0}}])
    assert brief("shipping") == before
    history.append(retest)
    result = brief("shipping")
    assert result["repeated_check_count"] == 4
    assert [row["check"] for row in result["recommendations"]] == ["waybill", "carton", "dispatch"]
    lead = result["recommendations"][0]
    assert lead["evidence"]["examples"] == ["shipping", "peer"]
    assert lead["evidence"]["comparison"] == "clean"
    assert [row["check"] for row in brief()["recommendations"]] == list(old)
    assert [row["check"] for row in brief("peer")["recommendations"]] == list(old)
    assert brief("shipping", "invoice")["recommendations"][0]["evidence"]["later_pass"] == 1


def test_focus_only_classifies_commands_for_checks_the_ticket_failed(monkeypatch):
    class OtherCheck(dict):
        def get(self, key, default=None):
            assert key != "command", "unrelated peer command"
            return super().get(key, default)

    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    failed = _verdict("fail", ("open", "fail"), ("fixed", "fail"))
    passed = _verdict("pass", ("fixed", "pass"), ("open", "pass"))
    peer = _verdict("fail", ("open", "fail"), ("fixed", "fail"))
    peer["detail"]["evidence"].append(OtherCheck(check="other", command="private", result="fail"))
    records = [
        {"ticket": "peer", "history": [peer]},
        {"ticket": "good", "history": [passed]},
        {"ticket": "target", "history": [failed, _verdict("fail", ("fixed", "pass"), ("open", "fail"))]},
    ]
    result = improve.report(None, records=records, brief=True, ticket="target")
    assert result["runs_examined"] == 3
    assert [r["check"] for r in result["recommendations"]] == ["open", "fixed"]
    assert all(r["evidence"]["comparison"] == "good" for r in result["recommendations"])
    assert result["recommendations"][1]["evidence"]["later_pass"] == 1
    assert improve.report(None, records=records, brief=True, ticket="missing")["recommendations"] == []


def test_focus_keeps_every_copy_and_validates_unrelated_histories(monkeypatch):
    from factory_cli.common import FactoryError

    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    records = [
        {"ticket": "target", "history": [_verdict("fail", ("a", "fail")), _verdict("pass", ("b", "pass"))]},
        {"ticket": "peer", "history": [_verdict("fail", ("a", "fail"), ("b", "fail"))]},
        {"ticket": "target", "history": [_verdict("fail", ("b", "fail"))]},
        {"ticket": "good", "history": [_verdict("pass", ("a", "pass"), ("b", "pass"))]},
    ]
    for order in (records, list(reversed(records))):
        report = improve.report(None, records=order, brief=True, ticket="target")
        assert [r["check"] for r in report["recommendations"]] == ["a", "b"]
        # The two copies disagree on b. No passing ticket can resolve that conflict.
        assert [r["evidence"]["comparison"] for r in report["recommendations"]] == ["good", None]
    records.append({"ticket": "unrelated", "history": None})
    with pytest.raises(FactoryError, match="Invalid run history"):
        improve.report(None, records=records, brief=True, ticket="missing")


def test_focused_brief_reads_each_history_once_per_request(monkeypatch):
    class History(list):
        reads = 0

        def __iter__(self):
            self.reads += 1
            return super().__iter__()

    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    fail = _verdict("fail", ("layout", "fail"))
    passed = _verdict("pass", ("layout", "pass"))
    records = [
        {"ticket": "target", "history": History([fail])},
        {"ticket": "peer", "history": History([fail])},
        {"ticket": "good", "history": History([passed])},
    ]

    def evidence():
        result = improve.report(None, records=records, brief=True, ticket="target")
        lead, = result["recommendations"]
        return lead["evidence"]

    assert evidence()["later_pass"] == 0
    assert all(row["history"].reads == 1 for row in records)
    records[0]["history"].append(passed)
    assert evidence()["later_pass"] == 1
    assert all(row["history"].reads == 2 for row in records)


def test_the_focused_brief_distinguishes_opposite_results_with_identical_totals(monkeypatch):
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    fail = _verdict("fail", ("capacity", "fail"))
    recovered = _verdict("pass", ("capacity", "pass"))
    omitted = _verdict("pass", ("labels", "pass"))

    def handoff(local, other):
        records = [{"ticket": "desk", "history": [fail, local]},
                   {"ticket": "gate", "history": [fail, other]},
                   {"ticket": "control", "history": [recovered]}]
        lead, = improve.report(None, brief=True, ticket="desk", records=records)["recommendations"]
        return lead

    current, peer = handoff(fail, recovered), handoff(recovered, fail)
    assert current["evidence"] == peer["evidence"]
    assert "On desk, this check failed again" in current["investigation"]
    assert "On desk, this check passed on retest" in peer["investigation"]
    assert "no conclusive retest in the latest attempt" in handoff(omitted, fail)["investigation"]


def test_resume_uses_a_single_private_snapshot_for_one_bounded_lead(monkeypatch):
    monkeypatch.setattr(improve.runs, "list_runs", lambda _: pytest.fail("reread run files"))
    monkeypatch.setattr(improve.intent, "read_entries", lambda _: [])
    labels = [letter * 256 for letter in "abcdefgh"]
    fail = _verdict("fail", *((label, "fail") for label in labels))
    passed = _verdict("pass", *((label, "pass") for label in labels))
    target, peer, control = ("x" * 128, "y" * 128, "z" * 128)
    records = [{"ticket": target, "history": [fail]}, {"ticket": peer, "history": [fail]}]

    def lead(evidence):
        return improve.on_failure(None, target, evidence, records=records)

    assert not lead(fail["detail"]["evidence"])
    records.append({"ticket": control, "history": [passed]})
    assert not lead(None) and not lead([None, {}, {"result": "fail", "check": []}])
    hint = lead(fail["detail"]["evidence"])
    assert hint["examples"] == [target, peer] and hint["comparison"] == control
    assert hint["check"] == labels[0] and len(json.dumps(hint).encode()) <= 1200
    assert "private" not in json.dumps(hint)
