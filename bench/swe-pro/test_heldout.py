"""Tests for the held-out freeze: deterministic, disjoint from the dev set, salt-sensitive."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import heldout  # noqa: E402

IDS = [f"instance_repo__task-{n}" for n in range(40)]


def test_rank_is_deterministic_and_order_free():
    assert heldout.rank(IDS) == heldout.rank(list(reversed(IDS)))


def test_held_out_excludes_the_dev_set():
    dev = IDS[:10]
    assert not set(heldout.held_out(IDS, dev, 30)) & set(dev)


def test_held_out_takes_the_ranked_prefix():
    assert heldout.held_out(IDS, [], 5) == heldout.rank(IDS)[:5]


def test_salt_changes_the_order():
    assert heldout.rank(IDS, "a:") != heldout.rank(IDS, "b:")


def test_read_ids_skips_comments(tmp_path):
    path = tmp_path / "ids.txt"
    path.write_text("# header\nid-1\n\nid-2\n")
    assert heldout.read_ids(path) == ["id-1", "id-2"]
