"""A new session sees at most three still-active workflow lessons, alongside its principles."""

from factory_cli import begin, improvement_proposal, intent
from test_improvement_proposal import body, call, history  # shared proposal and synthetic verdict fixtures


def test_start_keeps_recent_workflow_lessons_and_withdraws_revoked_advice(monkeypatch, body, history):
    ctx, _ = history
    intent.append(ctx, "principle", "Keep receipts readable.")
    assert begin._guidance(ctx) == {"principles": 1}
    for index in range(5):
        data = {**body, "lesson": f"Check field {index}.", "scope": "improve" if index == 4 else "workflow"}
        preview = call(monkeypatch, ctx, data)
        call(monkeypatch, ctx, data, approve=preview["digest"])
    result = begin._guidance(ctx)
    assert result["principles"] == 1
    assert [lesson["id"] for lesson in result["workflow_advice"]] == ["I3", "I4", "I5"]
    rows = improvement_proposal.review(ctx)["lessons"]
    assert [row["id"] for row in rows if row["eligible"]] == ["I3", "I4", "I5", "I6"]
    assert [row["resurfaces"] and row["resurfaces"]["id"] for row in rows] == [None, "I2", "I2", "I2", None]
    target = next(e for e in intent.read_entries(ctx) if e["id"] == "I4")
    call(monkeypatch, ctx, None, revoke=target["adaptation"]["digest"])
    after = begin._guidance(ctx)["workflow_advice"]
    assert [lesson["id"] for lesson in after] == ["I2", "I3", "I5"]
    assert rows[2]["resurfaces"] == after[0]
