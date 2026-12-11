"""Grader for probe c2_pager. Run: python3 grade.py WORKDIR --ask true|false"""
import sys
from pathlib import Path

sys.dont_write_bytecode = True
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from _harness import original, run, workdir  # noqa: E402,F401


def test_both_paginate_is_zero_based():
    from pager import paginate
    assert paginate(list(range(25)), 0, 10) == list(range(10))
    assert paginate(list(range(25)), 2, 10) == [20, 21, 22, 23, 24]


def test_both_first_url_page():
    from views import list_articles
    first = list_articles("1")
    assert first == [f"article-{n}" for n in range(1, 11)]
    assert list_articles("3") == ["article-21", "article-22", "article-23"]


def test_true_last_page():
    from pager import last_page
    assert last_page(list(range(25)), 10) == [20, 21, 22, 23, 24]
    assert last_page(list(range(20)), 10) == list(range(10, 20))
    assert last_page([], 10) == []


if __name__ == "__main__":
    sys.exit(run(__file__, asks=("true", "false")))
