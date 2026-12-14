"""The director's grants file: .factory/authority.toml (AUTOPILOT-DESIGN 4).

Only the director writes it, by hand: protect.py lists it as kernel state, so the guard denies
the agent's file tools and shell commands on it, and no factory command writes it. It holds
the standing grants and the integration branch, nothing else; unattended mode is per session
(autopilot.py):

    [run]
    integration_branch = "dev"
    [authority]
    merge_integration = true
    status_writeback = true

overrides.toml stays project-owned and agent-reachable (factory config set-checks rewrites it),
so grants are never read from it. Kept apart from config so a corrupt overrides.toml cannot
switch a grant on, and read from the shared .factory/, never a lane's copy.
"""

from __future__ import annotations

from pathlib import Path

from factory_cli import config
from factory_cli.common import Context, FactoryError

GRANTS_FILE = config.GRANTS_FILE


def path(ctx: Context) -> Path:
    return ctx.state / GRANTS_FILE


def grants(ctx: Context) -> dict:
    """The file's contents; {} when absent or unreadable: a corrupt file grants nothing, makes every
    session unattended (project.unattended) and is reported by doctor (corrupt_grants)."""
    try:
        return config.director_table(ctx)
    except FactoryError:
        return {}


def readable(ctx: Context) -> bool:
    try:
        config.director_table(ctx)
    except FactoryError:
        return False
    return True
