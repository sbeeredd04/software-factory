"""How a verified run ends. seal, land, the gate after integrate, the resume note and every message that names the next step
ask here, so no two of them can name each other.

- `land`: a lane, where there is an integration branch. The kernel merges it; unattended with no remote it records
  merge-ready.
- `land --remote`: any other run in a project with a remote, and every unattended lane there. It opens the pull request.
- `seal`: no remote and nothing to merge, so the run ends with the work on its branch. So does a spike wherever it was
  verified: its result is the decision, which lies in .factory/.
"""

from __future__ import annotations

import contextlib

from factory_cli import config, land_approve, runs, setup_commit, tickets, unmerged
from factory_cli.common import Context, FactoryError

SEAL, LAND, REMOTE = "seal", "land", "land --remote"


def spike(ctx: Context, ticket: str) -> bool:
    with contextlib.suppress(FactoryError):  # a ticket nobody can read is no spike
        return tickets.meta(ctx, ticket)["kind"] == "spike"
    return False


def merges(ctx: Context, record: dict) -> bool:
    """The kernel merges this run's branch itself, so it is done only once it has landed."""
    return runs.lane_run(ctx, record) and unmerged.lands(ctx) and not spike(ctx, record["ticket"])


def step(ctx: Context, record: dict) -> str:
    """SEAL, LAND or REMOTE: what ends a run in integrate."""
    lane = merges(ctx, record)
    if spike(ctx, record["ticket"]) or not land_approve.has_remote(ctx):
        return LAND if lane else SEAL
    return LAND if lane and not land_approve.remote_only(ctx, record["ticket"]) else REMOTE


def command(ctx: Context, record: dict, session: str) -> str:
    verb, _, flag = step(ctx, record).partition(" ")
    return f"factory {verb} {record['ticket']} --session {session}" + (f" {flag}" if flag else "")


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
            f"'{found[0]}'. For '{named}' to count, push it (git push origin {named}), or the director names it in "
            f".factory/authority.toml ([run] integration_branch = \"{named}\")")
