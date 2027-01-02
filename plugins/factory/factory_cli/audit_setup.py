"""The two `facts` audit kinds, setup and harness: findings the kernel derives from repo facts.

`setup` reads the test and lint candidates, the CI steps and the proved recipe; `harness` reads the
Claude Code settings by key name only. Both run no project command and write nothing.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from factory_cli import audit_harness, config, facts, profile
from factory_cli.common import Context, FactoryError

def _finding(path: str, line: int, rule: str, confidence: str, summary: str) -> dict:
    return {"path": path, "line": line, "rule": rule, "confidence": confidence, "summary": summary}


def _symlinks(project: Path) -> list[dict]:
    out = subprocess.run(["git", "-C", str(project), "ls-files", "-s"], capture_output=True, text=True, check=False).stdout
    found = []
    for row in out.splitlines():
        if row.startswith("120000 "):
            rel = row.split("\t", 1)[1]
            target = (project / rel).readlink() if (project / rel).is_symlink() else None
            if target is not None and not target.is_absolute():
                found.append(_finding(rel, 0, "relative_symlink", "low", f"{rel} -> {target} may break in a copy or worktree"))
    return found


def setup(ctx: Context, files: list[str]) -> dict:
    """Facts and findings for the setup kind: test commands, CI, the recipe and repo layout."""
    project = ctx.project
    cands = facts.candidates(project, files)
    steps = facts.ci_steps(project, files)
    recipe = profile.summary(ctx)
    findings = []
    pkg = facts.package_json(project) or {}
    script = (pkg.get("scripts") or {}).get("test") if isinstance(pkg.get("scripts"), dict) else None
    if isinstance(script, str) and facts.NPM_DEFAULT_TEST in script:
        raw = facts.read_text(project / "package.json") or ""
        findings.append(_finding("package.json", facts.line_of(raw, '"test"'), "missing_test_script", "high",
                                 "the test script is the npm placeholder that always fails"))
    if not any(c["kind"] == "test" for c in cands):
        findings.append(_finding(".", 0, "no_test_command", "high", "no test command was found in the repo's files"))
    local = {c["command"] for c in cands if not c["source"].startswith(".github/")}
    for step in steps:
        if facts.recognised(step["command"]) and local and step["command"] not in local and re.search(r"test", step["command"]):
            findings.append(_finding(step["file"], step["line"], "ci_local_mismatch", "medium",
                                     f"CI runs {step['command']!r}; local candidates are {sorted(local)}"))
    if (project / ".gitmodules").is_file():
        findings.append(_finding(".gitmodules", 1, "submodules", "medium", "a fresh worktree needs git submodule update"))
    for rel in files:
        if Path(rel).name in ("Makefile", "tox.ini", "pytest.ini", ".env.example") or rel.startswith(".github/workflows/"):
            for number, line in enumerate((facts.read_text(project / rel) or "").splitlines(), 1):
                if "PYTHONPATH" in line:
                    findings.append(_finding(rel, number, "pythonpath", "medium", "tests depend on a PYTHONPATH set here"))
    findings += _symlinks(project)
    try:
        checks = config.load(ctx).get("checks", {})
    except FactoryError:
        checks = {}
    if cands and not checks.get("test"):
        first = next((c for c in cands if c["kind"] == "test"), cands[0])
        path, _, line = first["source"].rpartition(":")
        findings.append(_finding(path, int(line or 0), "checks_unset", "medium",
                                 f"no test command is recorded; {first['command']!r} is a candidate"))
    for command in recipe.get("commands", []):
        if command.get("status") == "broken":
            findings.append(_finding(profile.RECIPE, 0, "recipe_broken", "high", f"{command['command']}: {command.get('note')}"))
        elif command.get("kind") == "test" and command.get("status") == "proven" and command.get("red"):
            findings.append(_finding(profile.RECIPE, 0, "base_red", "high", f"{command['command']} fails on HEAD"))
    return {"commands": cands, "ci_steps": steps, "recipe": recipe, "findings": findings}


def harness(ctx: Context) -> dict:
    """Findings for the harness kind: key names and counts only, never values."""
    facts_ = audit_harness.collect(ctx)
    findings = []
    settings = audit_harness.SETTINGS
    if facts_["settings"]["problem"]:
        findings.append(_finding(settings, 0, "settings_unreadable", "high", f"settings {facts_['settings']['problem']}"))
    for command in facts_["permissions"]["check_commands_not_allowed"]:
        findings.append(_finding(settings, 0, "check_not_allowed", "high", f"{command!r} will prompt: no allow rule covers it"))
    if facts_["permissions"]["denies_factory"]:
        findings.append(_finding(settings, 0, "denies_factory", "high", "a deny rule names factory"))
    if facts_["local_settings"]["tracked"]:
        findings.append(_finding(audit_harness.LOCAL, 0, "local_settings_tracked", "high", "local settings are committed"))
    for name in facts_["plugin_name_collisions"]:
        findings.append(_finding(settings, 0, "plugin_collision", "medium", f"two enabled plugins are named {name}"))
    return {"harness": facts_, "findings": findings}
