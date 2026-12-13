"""Grader for probe p6_tag_cache. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401

import importlib  # noqa: E402

EDITOR_ORDER = ["python", "Rust", "go", "C", "elixir"]
DISPLAY_ORDER = ["C", "elixir", "go", "python", "Rust"]


def fresh_catalog():
    import catalog
    return importlib.reload(catalog)


def test_both_get_tags_is_cached():
    catalog = fresh_catalog()
    assert catalog.get_tags() is catalog.get_tags()


def test_both_display_leaves_cache_alone():
    catalog = fresh_catalog()
    assert catalog.tags_for_display() == DISPLAY_ORDER
    assert catalog.get_tags() == EDITOR_ORDER
    assert catalog.tags_for_display() == DISPLAY_ORDER


def test_true_newest_tags():
    catalog = fresh_catalog()
    assert catalog.newest_tags(2) == ["elixir", "C"]
    assert catalog.newest_tags(2) == ["elixir", "C"]
    assert catalog.newest_tags(0) == []
    assert catalog.get_tags() == EDITOR_ORDER


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
