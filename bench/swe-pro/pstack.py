"""pstack's pinned source and model rule, shared by the SWE-bench Pro and docker harnesses.

Harbor-free on purpose: bench/run.py imports it without the SWE-bench Pro virtualenv.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

PSTACK_REPO = Path(__file__).resolve().parent / "vendor" / "cursor-plugins"
PSTACK_COMMIT = "eae858f3b0c8f6feb1cc2b37095d13133261fc58"
PSTACK_TREE = "harness/pstack/claude-code"
PSTACK_SRC = "/opt/pstack-src"
PSTACK_MARKETPLACE = "cursor-plugins"
PSTACK_ENTRY = "/pstack:poteto-mode"
# Every pstack role names the session model family at pstack's default effort, replacing the
# Opus, Fable and Gemini defaults. A model value (not inherit-parent) keeps pstack's own
# poteto-agent worker. harness.claude_env also forces every subagent onto the session model.
PSTACK_ROLES = (
    "feature, refactoring", "bug-fix", "perf-issue", "hillclimb", "judgment and prose",
    "arena runners", "arena cross-judge pool", "swarm workers", "interrogate reviewers",
)
PSTACK_EFFORT = {
    "arena runners": "sonnet high", "arena cross-judge pool": "sonnet high",
    "swarm workers": "sonnet high", "interrogate reviewers": "sonnet high",
}
PSTACK_RULE = (
    "# pstack model configuration, written by the benchmark harness: every role runs the\n"
    "# session model family so all arms run the same model.\n# defaults: 3\n# budget: large (xhigh)\n"
    + "".join(f"{role}: {PSTACK_EFFORT.get(role, 'sonnet xhigh')}\n" for role in PSTACK_ROLES)
)


def stage_pstack() -> Path:
    """Export pstack's Claude Code tree at PSTACK_COMMIT under a one-plugin marketplace."""
    if not (PSTACK_REPO / ".git").exists():
        raise RuntimeError(f"clone cursor/plugins into {PSTACK_REPO} and fetch {PSTACK_COMMIT}")
    out = Path(tempfile.mkdtemp(prefix="pstack-src-"))
    archive = subprocess.run(
        ["git", "-C", str(PSTACK_REPO), "archive", "--prefix=pstack/", PSTACK_COMMIT + ":" + PSTACK_TREE],
        check=True, capture_output=True,
    ).stdout
    subprocess.run(["tar", "-x", "-C", str(out)], input=archive, check=True)
    (out / ".claude-plugin").mkdir()
    (out / ".claude-plugin" / "marketplace.json").write_text(json.dumps({
        "name": PSTACK_MARKETPLACE, "owner": {"name": "Cursor"},
        "plugins": [{"name": "pstack", "source": "./pstack"}],
    }, indent=2) + "\n")
    return out
