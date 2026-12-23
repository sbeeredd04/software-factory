"""Shared kernel helpers (ARCHITECTURE.md AD-4): atomic writes leave no partial state."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

from factory_cli import common


def test_atomic_write_failure_keeps_target_and_leaves_no_temp(tmp_path: Path, monkeypatch) -> None:
    target = tmp_path / "record.json"
    target.write_text("original\n", encoding="utf-8")

    def broken_replace(src: str, dst: str) -> None:
        raise OSError("disk full")

    monkeypatch.setattr(os, "replace", broken_replace)
    with pytest.raises(OSError):
        common.atomic_write(target, "new\n")
    assert target.read_text(encoding="utf-8") == "original\n"
    assert sorted(p.name for p in tmp_path.iterdir()) == ["record.json"]


def test_a_file_name_that_is_no_utf8_is_written_and_read_back_as_it_is() -> None:
    name = b"caf\xe9.py".decode("utf-8", "surrogateescape")
    assert json.loads(common.dumps({"path": name}).encode("utf-8")) == {"path": name}


def test_atomic_write_replaces_content(tmp_path: Path) -> None:
    target = tmp_path / "a" / "b.txt"
    common.atomic_write(target, "x\n")
    assert target.read_text(encoding="utf-8") == "x\n"
    assert sorted(p.name for p in target.parent.iterdir()) == ["b.txt"]
