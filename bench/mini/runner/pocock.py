"""Matt Pocock's skills (github.com/mattpocock/skills): the pin and staging for the pocock arm.

Standard library only; never calls claude. Mirrors swe-pro/pstack.py: a git-ignored local clone
at a pinned commit is exported with git archive and copied into the container at setup, so
nothing is fetched at trial time.

Their README installs Claude Code from the official marketplace
(`claude plugin install mattpocock-skills@claude-plugins-official`). That listing pins its own
sha and is fetched over the network, so the harness uses the fallback their ADR 0002 keeps for
installing the repo directly: the repo is its own one-plugin marketplace ("mattpocock"), whose
plugin "mattpocock-skills" lists its skills in .claude-plugin/plugin.json.
"""
from __future__ import annotations

import json
import subprocess
import tempfile
from pathlib import Path

POCOCK_REPO = Path(__file__).resolve().parents[2] / "swe-pro" / "vendor" / "mattpocock-skills"
POCOCK_URL = "https://github.com/mattpocock/skills"
POCOCK_COMMIT = "5da0a4333732cf4228a9a8cdb3559d0032ae96ef"  # 5da0a43, 2026-12-04, plugin 1.3.2
POCOCK_SRC = "/opt/pocock-src"
POCOCK_MARKETPLACE = "mattpocock"
POCOCK_PLUGIN = "mattpocock-skills"
# The entry: /implement is the README's "build the work described by a spec" skill. It is
# user-invoked only (disable-model-invocation), so without this prefix the arm would get only
# the model-invoked skills. Plugin skills are namespaced <plugin>:<skill>.
POCOCK_ENTRY = f"/{POCOCK_PLUGIN}:implement"
# Exactly the skills plugin.json ships at POCOCK_COMMIT (27). misc/, in-progress/ and
# deprecated/ are not in the plugin and are not installed.
POCOCK_SKILLS = (
    "ask-matt", "diagnosing-bugs", "grill-with-docs", "triage", "improve-codebase-architecture",
    "setup-matt-pocock-skills", "tdd", "to-spec", "to-tickets", "wayfinder", "implement",
    "implement-spec", "prototype", "research", "domain-modeling", "codebase-design", "code-review",
    "pr", "retro", "wizard", "grill-me", "grilling", "handoff", "teach", "to-questionnaire",
    "wait-what", "writing-for-agents",
)


def plugin_skills(root: Path) -> list[str]:
    """The skill names a staged tree's .claude-plugin/plugin.json ships."""
    data = json.loads((root / ".claude-plugin" / "plugin.json").read_text())
    return [Path(p).name for p in data.get("skills") or []]


def stage_pocock(repo: Path = POCOCK_REPO, commit: str = POCOCK_COMMIT) -> Path:
    """Export the repo at commit into a temp dir; refuse when its plugin.json is not the pinned set."""
    if not (repo / ".git").exists():
        raise RuntimeError(f"clone {POCOCK_URL} into {repo} and fetch {commit}")
    out = Path(tempfile.mkdtemp(prefix="pocock-src-"))
    try:
        archive = subprocess.run(["git", "-C", str(repo), "archive", commit],
                                 check=True, capture_output=True).stdout
        subprocess.run(["tar", "-x", "-C", str(out)], input=archive, check=True)
        market = json.loads((out / ".claude-plugin" / "marketplace.json").read_text())
        names = [p.get("name") for p in market.get("plugins") or []]
        if market.get("name") != POCOCK_MARKETPLACE or POCOCK_PLUGIN not in names:
            raise RuntimeError(f"{commit}: marketplace is not {POCOCK_PLUGIN}@{POCOCK_MARKETPLACE}")
        if tuple(plugin_skills(out)) != POCOCK_SKILLS:
            raise RuntimeError(f"{commit}: plugin.json skills differ from the recorded POCOCK_SKILLS")
    except (OSError, ValueError, RuntimeError, subprocess.CalledProcessError):
        subprocess.run(["rm", "-rf", str(out)], check=False)
        raise
    return out
