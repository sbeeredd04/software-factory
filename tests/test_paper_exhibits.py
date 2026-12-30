"""Check that both reading formats and the audit index count the same exhibits."""

import re

import pytest

from conftest import REPO


@pytest.mark.parametrize("kind", ["Figure", "Table"])
def test_paper_exhibit_numbers(kind):
    paper = REPO / "docs" / "paper"
    tex = (paper / "brief.tex").read_text(encoding="utf-8")
    text = (paper / "README.md").read_text(encoding="utf-8")
    guide = (paper / "BUILD.md").read_text(encoding="utf-8")
    blocks = re.findall(r"\\begin\{" + kind.lower() + r"\}(.*?)\\end\{" + kind.lower() + r"\}", tex, re.S)
    assert blocks and all(block.count(r"\caption{") == 1 for block in blocks)
    numbers = [int(n) for n in re.findall(r"^\*" + kind + r" (\d+)\.", text, re.M)]
    exhibit_column = "\n".join(re.findall(r"^\| ([^|]+)\|", guide, re.M))
    indexed = [int(n) for n in re.findall(kind + r" (\d+)\b", exhibit_column)]
    assert numbers == list(range(1, len(blocks) + 1))
    assert sorted(indexed) == numbers
