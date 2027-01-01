"""Read-only paired trial decisions through the public sstack entry point."""

import json

import pytest

from test_improve import alias, snapshot


def trial(metric="completed"):
    cases = []
    for role, gain in (("fresh", 2), ("handoff", 1), ("control", 0)):
        before = {"completed": 1, "protected": True}
        after = before.copy()
        if metric == "completed":
            after["completed"] += gain
        else:
            before[metric], after[metric] = 10, 10 - gain
        cases.append(dict(id=role + "-1", role=role, available=3, before=before, after=after))
    return dict(schema=1, sources=["source-a", "source-b"], metric=metric, minimum_gain=3, cases=cases)


def evaluate(project, evidence, decision):
    before = snapshot(project)
    code, data, raw = alias(project, "improve", "--trial", stdin=json.dumps(evidence))
    assert code == 0 and data["decision"] == decision
    assert data["read_only"] is True and data["adoption_authorized"] is False
    assert "private" not in raw and "source-a" not in raw
    assert snapshot(project) == before
    return data


@pytest.mark.parametrize("metric", ["completed", "tokens", "developer_seconds", "elapsed_ms", "evidence_bytes"])
def test_meeting_threshold_earns_review_only(project, metric):
    result = evaluate(project, trial(metric), "review")
    assert (result["before"], result["after"]) == ((3, 6) if metric == "completed" else (30, 27))
    assert result["metric"] == metric and result["cases"] == 3
    assert result["gain"] == result["minimum_gain"] == 3 and result["fresh_gain"] == 2
    assert result["holds"] == result["losses"] == []
    assert not (project / ".factory").exists()


def test_lower_cost_without_verified_work_is_inconclusive(project):
    evidence = trial("developer_seconds")
    for index, case in enumerate(evidence["cases"]):
        case["before"]["completed"] = case["after"]["completed"] = 0
        result = evaluate(project, evidence, "hold")
        assert "no_verified_output:" + case["id"] in result["holds"]
        assert len(result["holds"]) == index + 1


def test_history_is_neither_included_nor_updated(cli, project):
    assert cli(project, "intent", "append", "--type", "lesson", "--source", "event", "--text", "private")[0] == 0
    assert snapshot(project)
    evidence = trial()
    evidence["cases"].append({**evidence["cases"][0], "id": "fresh-2"})
    result = evaluate(project, evidence, "review")
    assert result["fresh_gain"] == 4 and result["gain"] == 5 and result["cases"] == 4


def test_hold_for_incomplete_comparison_or_no_fresh_improvement(project):
    for index, role in enumerate(("fresh", "handoff", "control")):
        evidence = trial()
        evidence["cases"].pop(index)
        assert "missing_" + role in evaluate(project, evidence, "hold")["holds"]
    evidence = trial()
    evidence["sources"].pop()
    evidence["minimum_gain"] = 4
    assert set(evaluate(project, evidence, "hold")["holds"]) == {"insufficient_sources", "below_minimum_gain"}
    evidence = trial()
    evidence["cases"][0]["after"]["completed"] = 1
    evidence["minimum_gain"] = 1
    assert evaluate(project, evidence, "hold")["holds"] == ["no_fresh_gain"]


def test_unknown_protection_and_prior_failure_hold_but_new_failure_vetoes(project):
    for arm, value in (("before", False), ("before", None), ("after", None)):
        evidence = trial()
        evidence["cases"][2][arm]["protected"] = value
        result = evaluate(project, evidence, "hold")
        assert result["holds"] == ["unverified_protection:control-1"] and result["losses"] == []
    evidence = trial()
    evidence["cases"][2]["after"]["protected"] = False
    result = evaluate(project, evidence, "reject")
    assert result["losses"] == [{"case": "control-1", "reason": "protected_failure"}]


def test_any_loss_overrides_missing_evidence_and_aggregate_gain(project):
    for metric, field, value, reason in [
        ("completed", "completed", 0, "lost_outcome"),
        ("tokens", "completed", 0, "lost_outcome"),
        ("tokens", "tokens", 11, "higher_cost"),
    ]:
        evidence = trial(metric)
        evidence["minimum_gain"] = 1
        evidence["cases"].pop()
        evidence["cases"][1]["after"][field] = value
        result = evaluate(project, evidence, "reject")
        assert result["gain"] >= 1 and result["holds"] == ["missing_control"]
        assert result["losses"] == [{"case": "handoff-1", "reason": reason}]


def invalid(project, raw):
    code, data, output = alias(project, "improve", "--trial", stdin=raw)
    assert code == 1 and data["error"]["code"] == "invalid_trial"
    assert "private" not in output and "decision" not in data
    assert not (project / ".factory").exists()


def test_reject_malformed_or_ambiguous_json(project):
    valid = json.dumps(trial())
    for raw in ("", "null", "[]", '{"private":', valid + valid,
                valid.replace('"schema":', '"schema": 0, "schema":'),
                valid.replace('"protected":', '"protected": false, "protected":', 1)):
        invalid(project, raw)


def test_reject_invalid_identifiers_structures_and_measurements(project):
    for edit in [
        {"schema": True}, {"minimum_gain": 0}, {"minimum_gain": True}, {"metric": []},
        {"sources": ["a", "a"]}, {"sources": ["fresh-1", "b"]}, {"sources": ["private text"]},
        {"cases": [None]}, {"command": "private"},
    ]:
        invalid(project, json.dumps({**trial(), **edit}))
    for edit in [{"id": "control-1"}, {"role": "unknown"}, {"available": False}, {"before": None}]:
        evidence = trial()
        evidence["cases"][0].update(edit)
        invalid(project, json.dumps(evidence))
    for edit in [{"completed": 4}, {"completed": True}, {"protected": 1}, {"tokens": -1},
                 {"tokens": 1.5}, {"tokens": False}, {"command": "private"}]:
        evidence = trial("tokens")
        evidence["cases"][0]["after"].update(edit)
        invalid(project, json.dumps(evidence))


def named_trial(metric="completed"):
    evidence = trial(metric)
    evidence["schema"] = 2
    for case in evidence["cases"]:
        case["available"] = ["cancel", "book", "export"]
        for arm in ("before", "after"):
            row = case[arm]
            row["completed"] = case["available"][:row["completed"]]
    return evidence


def test_named_trial_exposes_a_substitution_even_if_the_total_grows(project):
    data = named_trial()
    evaluate(project, data, "review")
    data["cases"][1]["after"]["completed"] = ["book", "export"]
    result = evaluate(project, data, "reject")
    assert result["gain"] == 3
    assert result["losses"] == [{"case": "handoff-1", "reason": "lost_outcome", "missing": ["cancel"]}]


def test_named_trial_cannot_buy_a_lost_capability_with_a_cost_saving(project):
    data = named_trial("developer_seconds")
    evaluate(project, data, "review")
    data["cases"][0]["after"]["completed"] = ["export"]
    assert evaluate(project, data, "reject")["losses"][0]["missing"] == ["cancel"]
    data["cases"][0]["before"]["completed"] = []
    data["cases"][0]["after"]["completed"] = []
    assert "no_verified_output:fresh-1" in evaluate(project, data, "hold")["holds"]


def test_named_trial_rejects_malformed_and_unknown_outcomes(project):
    for key, values in [("available", [[], ["cancel", "cancel"], ["a b"], 3, [None]]),
                        ("completed", [1, ["refund"], ["cancel", "cancel"], [["book"]], "book"])]:
        for value in values:
            evidence = named_trial()
            row = evidence["cases"][0]
            (row if key == "available" else row["after"])[key] = value
            invalid(project, json.dumps(evidence))
    invalid(project, json.dumps({**named_trial(), "schema": 1}))
    invalid(project, json.dumps({**trial(), "schema": 2}))


def test_named_retention_grid():
    from pathlib import Path
    import subprocess
    import sys

    root = Path(__file__).resolve().parents[1] / "docs/paper/research"
    raw = subprocess.check_output([sys.executable, "-B", str(root / "retention.py")])
    assert raw == (root / "retention.json").read_bytes()
    observed = json.loads(raw)
    assert observed["counts_missed_losses"] == {"hold": 54, "review": 28}
    assert observed["named"] == {"hold": 16, "review": 65, "reject": 175}


@pytest.mark.parametrize("metric", ["completed", "elapsed_ms"])
def test_equal_gains_can_cover_different_numbers_of_new_requests(project, metric):
    def compare(gains):
        evidence = trial(metric)
        pair = evidence["cases"].pop(0)
        for i, gain in enumerate(gains):
            after = dict(pair["before"])
            after[metric] += gain if metric == "completed" else -gain
            evidence["cases"].append({**pair, "id": f"fresh-{i}", "after": after})
        return evaluate(project, evidence, "review")

    narrow, broad = compare([0, 2]), compare([1, 1])
    narrow_roles = narrow.pop("metric_by_role")
    broad_roles = broad.pop("metric_by_role")
    assert narrow == broad
    assert narrow_roles == {
        "fresh": {"better": 1, "tied": 1, "worse": 0},
        "handoff": {"better": 1, "tied": 0, "worse": 0},
        "control": {"better": 0, "tied": 1, "worse": 0},
    }
    assert broad_roles == {**narrow_roles, "fresh": {"better": 2, "tied": 0, "worse": 0}}


def test_metric_direction_is_separate_from_lost_protection(project):
    evidence = trial("tokens")
    evidence["cases"].pop(1)
    evidence["cases"][0]["after"]["protected"] = False
    evidence["cases"][1]["after"]["tokens"] += 1
    result = evaluate(project, evidence, "reject")
    assert result["metric_by_role"] == {
        "fresh": {"better": 1, "tied": 0, "worse": 0},
        "handoff": {"better": 0, "tied": 0, "worse": 0},
        "control": {"better": 0, "tied": 0, "worse": 1},
    }
    assert [row["reason"] for row in result["losses"]] == ["protected_failure", "higher_cost"]
    assert "missing_handoff" in result["holds"]
