"""Reproduce the public selector study against this checkout."""

import subprocess
import sys

from conftest import REPO


def test_read_deletion_counts_match_the_saved_study():
    script = REPO / "docs" / "paper" / "research" / "reach.py"
    output = subprocess.check_output([sys.executable, "-B", str(script)], text=True)
    assert output == script.with_suffix(".json").read_text(encoding="utf-8")
