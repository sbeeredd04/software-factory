"""protect: a kernel-state denial names only the command that owns that path."""

from __future__ import annotations

import pytest

from factory_cli import protect


@pytest.mark.parametrize(("rel", "way"), [
    ("runs/t1.json", "factory run"),
    ("intent/log.jsonl", "factory intent append and factory intent render"),
    ("profile/breaks/x.py", "factory principle prove"),
    ("queue/state.json", "factory queue"),
    ("", "factory commands"),
])
def test_the_reason_names_the_owning_command(rel: str, way: str):
    assert protect._way(rel) == way


def test_the_reason_lists_one_way_not_all():
    reason = protect.KERNEL_REASON.format(path=".factory/runs/t1.json", way=protect._way("runs/t1.json"))
    assert "factory run" in reason and "factory queue" not in reason
