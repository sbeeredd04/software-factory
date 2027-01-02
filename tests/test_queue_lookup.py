"""Looking up a pending ID only needs the fields shared with queue import."""

from conftest import PLUGIN
from factory_cli import queue_local
from factory_cli.common import Context
from test_queue import ticket


def test_lookup_skips_the_content_digest_and_observes_rewrites(project, monkeypatch):
    path = ticket(project, "shipping", "Print labels", "id: not-a-header", "id: 'packing'\n")
    ctx = Context(project, PLUGIN)
    source = queue_local.LocalBackend(ctx, "backlog")
    calls = []
    digest = queue_local._digest

    def counting(text):
        calls.append(text)
        return digest(text)

    monkeypatch.setattr(queue_local, "_digest", counting)
    root = ctx.state / "tickets"
    assert source.contains("packing", root)
    assert not source.contains("shipping", root)
    assert not source.contains("not-a-header", root)
    path.write_text("---\nid: >-\n  delivery\n---\n", encoding="utf-8")
    assert source.contains("delivery", root)
    assert not source.contains("packing", root)
    assert calls == []
    assert source.items()[0]["digest"] == digest(path.read_text(encoding="utf-8"))
    assert len(calls) == 1
