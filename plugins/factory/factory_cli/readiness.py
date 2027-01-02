"""Read-only onboarding from existing project evidence. No aggregate readiness score."""
from __future__ import annotations

import os
from pathlib import Path

from factory_cli import (
    audit_harness, authority, config, facts, feature_index, feature_select, features, intent,
    principle_checks, profile, project, setup, setup_commit,
)
from factory_cli.common import Context, FactoryError, run_git


def _installation(ctx):
    if project.read_installed(ctx) is None:
        return {"installed": False, "healthy": False, "profile": None, "faults": []}
    result = setup.diagnose(ctx, local_only=True)
    return {"installed": True, "healthy": result["healthy"], "profile": result.get("profile", "claude"),
            "faults": sorted({f["code"] for f in result["faults"]}),
            "remote_branch": "unverified",
            "setup_record_committed": bool(run_git(ctx.project, "ls-tree", "HEAD", "--", setup_commit.INSTALLED))
            if setup_commit.has_commit(ctx) else False}


def _inventory(ctx):
    files = facts.git_files(ctx.project)
    names = [p for p in files if p.lower().endswith(".md") and not p.startswith(".factory/")]
    def sources(*terms):
        return sorted((p for p in names if any(t in Path(p).stem.lower() for t in terms)),
                      key=lambda p: (p.count("/"), p))[:5]
    checks = facts.candidates(ctx.project, files)
    return {"languages": list(facts.languages(files))[:6],
            "managers": sorted({p["manager"] for p in facts.package_managers(files)}),
            "guides": sources("agents", "claude", "contributing"),
            "principle_sources": sources("principle", "convention", "standards", "guideline"),
            "architecture": sources("architecture", "design", "adr"),
            "feature_sources": sources("feature"),
            "submodules": ".gitmodules" in files,
            "check_candidates": len(checks), "lint_candidates": sum(c["kind"] == "lint" for c in checks)}


def _principles(ctx):
    view = principle_checks.show(ctx)
    return {"registered": len(view["advisory"]) + len(view["enforced"]),
            **{name: len(view[name]) for name in ("advisory", "enforced", "unproven", "coverage_gaps")}}


def _graph(ctx):
    data = features.load(ctx) or {}
    gaps = feature_select.coverage_gaps(data, data)
    links = feature_index._graph(data, detail=False)
    return {"mapped": len(data), "declared_links": links["declared_links"], "unassigned_links": links["unassigned"],
            "declared_link_checks": links["assigned_checks"] + links["stale_checks"],
            "invalid_link_checks": links["stale_checks"],
            **{k: len(gaps[k]) for k in ("unmapped", "without_tests", "reads_without_writer")},
            "behavior": "unverified"}


def _verification(ctx):
    checks = config.load(ctx)["checks"]
    recipe = profile.summary(ctx)
    if recipe["status"] not in {"proven", "missing", "unproven", "broken"}:
        raise ValueError("Unknown recipe status")
    return {"tests": len(checks["test"]), "lint": len(checks["lint"]),
            "recipe": recipe["status"], "stale": recipe["stale"]}


def _memory(ctx):
    data = intent.current_view(ctx)
    return {"active": len(data["active"]), "pending": len(data["pending"]),
            "decisions": sum(row["type"] == "decision" for row in data["active"]),
            "lessons": sum(row["type"] == "lesson" for row in data["active"])}


def _autonomy(ctx):
    policy = authority.table(ctx)
    return {"unattended_session": project.unattended(ctx), "integration_branch": config.integration_branch(ctx),
            "merge_integration": policy["merge_integration"], "push_feature_branches": policy["push_feature_branches"]}


def _harness(ctx):
    info = audit_harness.collect(ctx)
    permissions = info["permissions"]
    return {"claude_project_settings": info["settings"]["present"],
            "settings_problem": bool(info["settings"]["problem"]),
            "claude_checks_without_allow_rule": len(permissions["check_commands_not_allowed"]),
            "project_command": (ctx.project / ".claude/commands/sstack.md").is_file(),
            "project_skills": {d: (ctx.project / d / "skills/sstack/SKILL.md").is_file()
                               for d in (".agents", ".claude", ".cursor")},
            "reviewer": "unverified", "hooks": "unverified", "permissions": "unverified"}


def _recommend(report):
    install = report["installation"]
    if report["repository"] != "committed":
        yield "Confirm the target Git repository and its first approved commit before setup."
    if install.get("installed") is False:
        yield "Offer project setup. Explain the files and local commit before any change."
    elif install.get("healthy") is False:
        yield "Inspect sstack doctor and resolve the installation faults before delivery."
    elif install.get("setup_record_committed") is False:
        yield "Review pending setup files separately from the product change."
    harness = report["harness"]
    if harness.get("project_command") or any(harness.get("project_skills", {}).values()):
        yield "Check which sstack source the host selected. Preserve existing project entries."
    if report["unreadable"]:
        yield "Inspect the unreadable sections before relying on their evidence."
    if report["principles"].get("registered") == 0:
        if report["project"].get("principle_sources") or report["project"].get("guides"):
            yield "Reconcile existing guidance with the request. Present conflicts before registering agreed principles."
        else:
            yield "Identify any unstated behavior the change must preserve before recording principles."
    elif report["principles"].get("unproven") or report["principles"].get("coverage_gaps"):
        yield "Review principle checks with missing evidence before depending on enforcement."
    elif report["principles"].get("advisory"):
        yield "Identify advisory principles with testable conditions. Keep judgment calls advisory."
    checks = report["verification"]
    if checks.get("tests") == 0 or checks.get("recipe") in ("missing", "unproven", "broken") or checks.get("stale"):
        yield "Inspect sstack diagnose and plan project checks. Obtain approval before proving or recording a recipe."
    if checks.get("lint") == 0 and report["project"].get("lint_candidates"):
        yield "Compare the discovered lint checks with the project workflow before adding any to the configuration."
    graph = report["features"]
    if graph.get("mapped") == 0:
        yield "Start the map with the requested behavior, its dependencies and a regression check."
    elif any(graph.get(k) for k in ("unmapped", "without_tests", "unassigned_links", "invalid_link_checks", "reads_without_writer")):
        yield "Inspect affected feature gaps before relying on the map."
    if report["memory"].get("pending"):
        yield "Review pending decisions relevant to the request. Only settled decisions are binding."
    if report["project"].get("submodules"):
        yield "Confirm repository ownership and integration targets before work crosses a submodule boundary."
    if report["harness"].get("settings_problem"):
        yield "Inspect the project harness configuration before relying on it."
    if report["autonomy"].get("unattended_session"):
        yield "Verify actual host enforcement and role availability before unattended delivery."


def inspect(ctx: Context) -> dict:
    try:
        inside = run_git(ctx.project, "rev-parse", "--is-inside-work-tree").strip() == "true"
    except FactoryError:
        inside = False
    if not inside:
        return {"schema": 1, "repository": "outside", "recommendations": [
            "Select the intended Git checkout before setup. Keep the request available."]}
    paths = ("installed.json", "features.json", "overrides.toml", "authority.toml", "intent", "intent/log.jsonl",
             "intent/INTENT.md", "profile", profile.RECIPE, principle_checks.CHECKS, "cache", "cache/base-revert",
             "cache/base-revert/manifest.json", "autopilot", "autopilot/sessions.json")
    for root in {ctx.state, ctx.local_state}:
        if root.is_symlink() or any((root / name).is_symlink() for name in paths):
            raise FactoryError("project_scope", "Resolve linked project state before assessing this checkout.")
    report = {"schema": 1, "repository": "committed" if setup_commit.has_commit(ctx) else "unborn",
              "linked": ctx.lane, "unreadable": []}
    for key, reader in (("installation", _installation), ("project", _inventory), ("principles", _principles),
                        ("features", _graph), ("verification", _verification), ("memory", _memory),
                        ("autonomy", _autonomy), ("harness", _harness)):
        try:
            report[key] = reader(ctx)
        except (FactoryError, OSError, KeyError, TypeError, ValueError, AttributeError):
            report[key] = {"status": "unknown"}
            report["unreadable"].append(key)
    if ctx.project == Path.cwd() or ctx.project in Path.cwd().parents:
        report["scope"] = os.path.relpath(ctx.project)
    report["recommendations"] = list(_recommend(report))
    return report


def _command(args, ctx):
    # No remote, lazy object fetch, or filesystem monitor during local inspection.
    os.environ["GIT_ALLOW_PROTOCOL"] = ""
    count = int(os.environ.get("GIT_CONFIG_COUNT", 0))
    os.environ.update({"GIT_CONFIG_COUNT": str(count + 1), f"GIT_CONFIG_KEY_{count}": "core.fsmonitor",
                       f"GIT_CONFIG_VALUE_{count}": "false"})
    os.environ["GIT_OPTIONAL_LOCKS"] = "0"
    os.environ["GIT_NO_LAZY_FETCH"] = "1"
    return inspect(ctx)


def register(sub):
    parser = sub.add_parser("readiness", help="inspect onboarding and verification gaps without changing the project")
    parser.set_defaults(func=_command)
