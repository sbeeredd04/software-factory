"""How a verified run ends. seal, land, the gate after integrate, the resume note and every message that names the next step
ask here, so no two of them can name each other.

- `land`: a lane, where there is an integration branch. The kernel merges it; unattended with no remote it records
  merge-ready.
- `land --remote`: any other run in a project with a remote, and every unattended lane there. It opens the pull request.
- `seal`: no remote and nothing to merge, so the run ends with the work on its branch. So does a spike wherever it was
  verified: its result is the decision, which lies in .factory/.
"""

from __future__ import annotations

import json

from factory_cli import config, land_approve, project, runs, setup_commit, tickets, unmerged
from factory_cli.common import Context

SEAL, LAND, REMOTE = "seal", "land", "land --remote"
COMMIT = "commit only authorized ticket edits"
PRESERVE = "preserve unrelated edits in place and verify the ticket in a clean checkout if any remain"


def pending_names(paths: list[str]) -> str:
    """A path in the working tree tells us nothing about who may commit it."""
    names = ", ".join(json.dumps(name) for name in paths[:5])
    if len(paths) > 5:
        names += f" and {len(paths) - 5} more"
    return names


def pending(paths: list[str]) -> str:
    return f"Uncommitted changes: {pending_names(paths)}. {COMMIT.capitalize()}. {PRESERVE.capitalize()}."


def spike(ctx: Context, ticket: str) -> bool:
    """By the kind its work was judged as: an edit of ticket.md after the freeze makes no spike of a feature."""
    return tickets.judged_as(ctx, ticket) == "spike"


def merges(ctx: Context, record: dict) -> bool:
    """The kernel merges this run's branch itself, so it is done only once it has landed."""
    return runs.lane_run(ctx, record) and unmerged.lands(ctx) and not spike(ctx, record["ticket"])


def step(ctx: Context, record: dict) -> str:
    """SEAL, LAND or REMOTE: what ends a run in integrate."""
    lane = merges(ctx, record)
    if spike(ctx, record["ticket"]) or not land_approve.has_remote(ctx):
        return LAND if lane else SEAL
    return LAND if lane and not land_approve.remote_only(ctx, record["ticket"]) else REMOTE


def command(ctx: Context, record: dict, session: str | None) -> str:
    verb, _, flag = step(ctx, record).partition(" ")
    return f"{ctx.prog} {verb} {record['ticket']} {project.session_arg(session)}" + (f" {flag}" if flag else "")


def advice(ctx: Context, record: dict, session: str) -> str:
    """The command and what it does, as a sentence goes on after a colon."""
    does = {SEAL: "ends the run with " + ("its decision" if spike(ctx, record["ticket"]) else "the work on its branch"),
            LAND: "merges the lane", REMOTE: "opens the pull request"}[step(ctx, record)]
    return f"run {command(ctx, record, session)}, which {does}"


def only_here(ctx: Context) -> str | None:
    """Why an integration branch that exists is not where finished work goes, and the two ways to make it count."""
    named, found = config.load(ctx)["run"].get("integration_branch"), unmerged.shared(ctx)
    if not found or found[0] == named or named not in setup_commit.branches(ctx)[0]:
        return None
    return (f"the integration branch '{named}' is only here, and the remote has '{found[0]}', so finished work goes into "
            f"'{found[0]}'. For '{named}' to count, push it (git push {setup_commit.remote(ctx)} {named}), or the director names it in "
            f".factory/authority.toml ([run] integration_branch = \"{named}\")")
