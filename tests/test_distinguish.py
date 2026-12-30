"""Run the design comparison through the public CLI without a configured project."""

import json

import pytest

from conftest import PLUGIN
from test_improve import alias, snapshot


def sample():
    return json.loads((PLUGIN / "references" / "distinguish.json").read_text())


def compare(project, spec):
    before = snapshot(project)
    code, result, _ = alias(project, "distinguish", stdin=json.dumps(spec))
    assert code == 0 and result["read_only"] and result["scope"] == "supplied_models"
    assert snapshot(project) == before
    return result


def test_retry_needs_a_later_observation_and_no_project_state(project):
    example = sample()
    witness = compare(project, example)
    assert witness["trace"] == ["cancel", "cancel", "inspect"]
    assert witness["result"] == "different"
    assert (witness["left"], witness["right"]) == ("free-4", "free-6-or-more")
    assert not (project / ".factory").exists()
    # Observe only the immediate reply, forever.
    example["events"].remove("inspect")
    for model in ("left", "right"):
        for state in example[model]["states"].values():
            del state["inspect"]
    result = compare(project, example)
    assert result["result"] == "equivalent" and result["trace"] is None
    assert result["pairs_examined"] == 3


def test_event_order_only_breaks_shortest_ties(project):
    example = sample()
    example["right"]["states"]["held"]["inspect"][1] = "other"
    assert compare(project, example)["trace"] == ["inspect"]
    example["right"]["states"]["held"]["cancel"][1] = "also-other"
    assert compare(project, example)["trace"] == ["cancel"]
    example["events"].reverse()
    assert compare(project, example)["trace"] == ["inspect"]


def test_cyclic_models_with_different_internal_names_are_equivalent(project):
    example = sample()
    example["right"]["states"]["credited-again"]["inspect"][1] = "free-4"
    assert compare(project, example)["result"] == "equivalent"


@pytest.mark.parametrize("bad", [
    '[]', 'not-json', '{"schema":1,"schema":1}', pytest.param(' ' * (1024 * 1024 + 1), id='over-limit'),
    {"events": ["cancel"]}, {"events": ["cancel", "cancel"]}, {"events": []},
    {"events": [["private"]]}, {"schema": True}, {"untrusted": "private"},
    {"left": {"start": "a", "states": {"a": {"cancel": ["x", "private"], "inspect": ["a", "ok"]}}}},
    {"right": {"start": "x", "states": {}}},
    {"right": {"start": "held", "states": {"held": {"inspect": ["held", "ok"], "cancel": "private"}}}},
])
def test_reject_invalid_and_incomplete_inputs_without_echoing_them(project, bad):
    raw = bad if isinstance(bad, str) else json.dumps(sample() | bad)
    code, result, output = alias(project, "distinguish", stdin=raw)
    assert code == 1 and result["error"]["code"] == "invalid_model"
    assert "private" not in output and not (project / ".factory").exists()
