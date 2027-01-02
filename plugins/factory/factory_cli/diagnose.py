"""`factory diagnose`: read-only JSON of repo facts and factory state, for factory:help.

It works before setup and writes nothing: no file, no index entry, no worktree. Each section is
read on its own, so one unreadable file gives that section an `error` and the rest still report.
Project commands are listed, never run; `factory profile prove` runs them.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable

from factory_cli import audit, audit_harness, config, facts, profile, project, setup
from factory_cli.common import Context, FactoryError

INSTRUCTION_FILES = ("CLAUDE.md", "AGENTS.md", ".claude/CLAUDE.md")


def _safe(read: Callable[[], object]) -> object:
    try:
        return read()
    except (FactoryError, OSError, KeyError, TypeError, ValueError) as exc:
        return {"error": f"{type(exc).__name__}: {exc}"}


def _repo(ctx: Context) -> dict:
    files = facts.git_files(ctx.project)
    steps = facts.ci_steps(ctx.project, files)
    return {
        "files": len(files),
        "languages": facts.languages(files),
        "package_managers": facts.package_managers(files),
        "candidates": facts.candidates(ctx.project, files),
        "ci": {"files": sorted({s["file"] for s in steps}), "steps": len(steps),
               "commands": [{**s, "recognised": facts.recognised(s["command"])} for s in steps]},
        "instructions": [
            {"path": name, "bytes": (ctx.project / name).stat().st_size}
            for name in INSTRUCTION_FILES if (ctx.project / name).is_file()
        ],
    }


def _factory(ctx: Context) -> dict:
    installed = project.read_installed(ctx) is not None
    doctor = setup.diagnose(ctx) if installed else {"healthy": False, "faults": []}
    checks = config.load(ctx).get("checks", {})
    return {
        "installed": installed,
        "healthy": doctor["healthy"],
        "faults": sorted({f["code"] for f in doctor["faults"]}),
        "status": project.status(ctx)["state"],
        "unattended": project.unattended(ctx),
        "checks": {"test": checks.get("test", []), "lint": checks.get("lint", [])},
    }


def diagnose(ctx: Context) -> dict:
    return {
        "schema": 1,
        "repo": _safe(lambda: _repo(ctx)),
        "harness": _safe(lambda: audit_harness.collect(ctx)),
        "factory": _safe(lambda: _factory(ctx)),
        "recipe": _safe(lambda: profile.summary(ctx)),
        "audits": _safe(lambda: audit.show(ctx, None)["reports"]),
    }


def register(sub: argparse._SubParsersAction) -> None:
    """Add first-use guidance and project inspection."""
    guide = sub.add_parser("help", help="show where to start in the terminal or in chat")
    guide.set_defaults(func=lambda args, ctx: {
        "first": "Run sstack readiness to find gaps, then sstack diagnose for candidate checks. Neither runs project tests.",
        "in_chat": {"Claude Code": "/factory:help", "Codex": "$sstack-help", "Cursor": "/sstack-help"},
        "personal": {"Claude Code": "/sstack", "Codex": "$sstack", "Cursor": "/sstack"},
        "readiness": "Use sstack readiness to see project gaps separately from installation health.",
        "reference": "sstack --help",
    })

    parser = sub.add_parser("diagnose", help="read-only JSON of repo facts and project state. Runs nothing")
    parser.set_defaults(func=lambda args, ctx: diagnose(ctx))
