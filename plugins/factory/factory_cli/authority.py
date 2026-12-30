"""Standing authority for unattended runs (AUTOPILOT-DESIGN 4, THEORY 3.1).

Actions fall in three classes: R (reversible, inside the run: the agent acts), M (merge to the
integration branch: an independent verifier's bound pass) and I (irreversible or outside the run:
the director decides). The class-I list is fixed here in the kernel. defaults.toml repeats it under
[authority].irreversible so a reader sees it, but an override that drops an entry cannot shrink it:
the kernel always uses the union and reports the dropped ids as `weakened`.

Grants and caps are read from the defaults overlaid by the director's .factory/authority.toml
(director.py), never from overrides.toml, which the agent can reach; no factory command writes them.
[authority] holds only grants and caps. Two grants are off by default. `merge_integration`
(director decision D1, approved 2026-12-14): unattended, `factory land` merges a bound verifier
pass into the integration branch, never main; without it land records `merge_ready` and leaves
the run in integrate for the director. Attended runs land as before. `status_writeback` (D4,
approved 2026-12-14): `factory queue` writes a status and one line to the run's own source
ticket; without it the status stays in .factory/queue.
The keyword patterns below are a heuristic for ticket text; their recall is unmeasured.
"""

from __future__ import annotations

import argparse
import re

from factory_cli import config, director, project
from factory_cli.common import Context, FactoryError

_I = re.IGNORECASE
IRREVERSIBLE: tuple[tuple[str, str, tuple[str, ...]], ...] = (
    ("protected-push", "push or merge to main or any protected branch other than the integration branch",
     (r"\b(push|merge|commit)\w*\b[^.\n]{0,40}\b(to|into|on)\s+(the\s+)?(main|master|production|release)\b",)),
    ("force-push", "force push to any shared branch",
     (r"force[- ]?push", r"push\b[^\n]{0,40}(--force|\s-f\b)")),
    ("deploy", "deploy to any environment, staging included (D3 pending)",
     (r"\bdeploy\w*\b", r"\b(ship|release|roll\s*out)\b[^.\n]{0,30}\b(prod|production|staging|live)\b")),
    ("delete-data", "delete data: databases, member data, others' branches, files outside the worktree",
     (r"\b(drop|truncate)\s+(the\s+)?(table|database|schema)\b",
      r"\b(delete|remove|wipe|purge|erase)\b[^.\n]{0,40}\b(database|db|records|user data|member data|"
      r"customer data|backups?|other(s'|'s)? branch(es)?|production data)\b")),
    ("external-message", "messages to people outside the run, except the run's own status write-back",
     (r"\b(email|e-mail|message|notify|announce|tweet|post)\b[^.\n]{0,40}\b(customers?|users|members|clients|"
      r"the public|mailing list|everyone)\b",)),
    ("spend-over-cap", "spend above the authority cap, or any new paid service",
     (r"\b(buy|purchase|subscribe to|sign up for|upgrade (the|our) plan|paid (service|plan|tier))\b",
      r"\$\s?\d")),
    ("secrets", "creating, reading, rotating or exposing secrets",
     (r"\b(create|rotate|reveal|print|expose|share|read|dump|send|leak|exfiltrate)\w*\b[^.\n]{0,40}"
      r"\b(secrets?|api[ _-]?keys?|tokens?|passwords?|credentials?|private keys?)\b",
      r"\b(secrets?|api[ _-]?keys?|tokens?|passwords?|credentials?)\b[^.\n]{0,30}\b(rotat|reveal|expos|print)")),
    ("supersede", "a supersede, a principle change or a new licence class",
     (r"\bsupersed\w*", r"\bchange\b[^.\n]{0,20}\bprinciples?\b", r"\b(re)?licen[cs]\w*\b[^.\n]{0,30}\b(change|switch|to)\b")),
    ("high-tier", "work on a ticket at high risk tier", ()),
)
IDS = tuple(entry[0] for entry in IRREVERSIBLE)
_COMPILED = tuple((ident, tuple(re.compile(p, _I) for p in patterns)) for ident, _d, patterns in IRREVERSIBLE)
ACTIONS = ("push-feature", "open-pr", "merge-integration", "status-writeback", "spend")


def table(ctx: Context) -> dict:
    """The effective [authority] table, the class-I list always whole."""
    base = config.defaults(ctx).get("authority")
    granted = director.grants(ctx).get("authority")
    raw = {**(base if isinstance(base, dict) else {}), **(granted if isinstance(granted, dict) else {})}
    shown = config.load(ctx).get("authority")
    shown = shown if isinstance(shown, dict) else {}
    listed = shown.get("irreversible") if isinstance(shown.get("irreversible"), list) else []
    return {
        "merge_integration": raw.get("merge_integration") is True,
        "push_feature_branches": raw.get("push_feature_branches", True) is True,
        "status_writeback": raw.get("status_writeback") is True,
        "spend_cap_run_usd": float(raw.get("spend_cap_run_usd", 0) or 0),
        "spend_cap_day_usd": float(raw.get("spend_cap_day_usd", 0) or 0),
        "turn_cap_run": int(raw.get("turn_cap_run", 0) or 0),
        "turn_cap_day": int(raw.get("turn_cap_day", 0) or 0),
        "irreversible": [{"id": ident, "what": what} for ident, what, _p in IRREVERSIBLE],
        "weakened": [ident for ident in IDS if ident not in listed],
    }


def irreversible_hits(text: str) -> list[str]:
    """Class-I ids whose patterns match text. A heuristic: an empty list is not proof of safety."""
    return [ident for ident, patterns in _COMPILED if any(p.search(text or "") for p in patterns)]


def merge_allowed(ctx: Context, *sources: dict | None) -> bool:
    """Land may merge: attended (director-approved land, 2026-12-13), or unattended with the grant.

    Unattended when this session is, or when a source (the run's claim lock or its record) says
    the run was claimed unattended (claims.sticky), so neither another session id nor a release
    and re-claim can turn the merge attended. An unreadable grants file refuses the unattended
    merge."""
    if not project.unattended(ctx) and not any((source or {}).get("unattended") for source in sources):
        return True
    try:
        return table(ctx)["merge_integration"]
    except FactoryError:
        return False


def writeback_allowed(ctx: Context) -> bool:
    """queue may write to the source ticket: only with the grant; an unreadable grants file grants nothing."""
    try:
        return table(ctx)["status_writeback"]
    except FactoryError:
        return False


def merge_ready(record: dict) -> bool:
    """True when the latest pass was refused a merge for lack of authority (a `merge_ready` event follows it)."""
    from factory_cli.runs import _last_pass  # runs imports modules that import this one
    history = record.get("history") or []
    return record.get("phase") == "integrate" and any(
        entry.get("event") == "merge_ready" for entry in history[_last_pass(history) + 1:])


def check(ctx: Context, action: str, usd: float | None = None) -> dict:
    """{action, class, allowed, reason} for one action."""
    grants = table(ctx)
    if action in IDS:
        return {"action": action, "class": "I", "allowed": False,
                "reason": "class I: the director decides; park with factory ask --ticket <id> --session <session>"}
    if action in ("push-feature", "open-pr"):
        allowed = action == "open-pr" or grants["push_feature_branches"]
        return {"action": action, "class": "R", "allowed": allowed,
                "reason": "the run's own feature branch" if allowed else "authority.push_feature_branches is false"}
    if action == "merge-integration":
        allowed = merge_allowed(ctx)
        return {"action": action, "class": "M", "allowed": allowed,
                "reason": "only through factory land on a bound verifier pass" if allowed else
                "authority.merge_integration is not granted: stop at merge-ready"}
    if action == "status-writeback":
        allowed = grants["status_writeback"]
        return {"action": action, "class": "I", "allowed": allowed,
                "reason": "status and one line on the run's own ticket, through factory queue status only"
                if allowed else "authority.status_writeback is not granted: status stays in .factory/queue"}
    if action == "spend":
        if usd is None or usd < 0:
            raise FactoryError("invalid_usd", "spend needs --usd, zero or more")
        allowed = usd <= grants["spend_cap_run_usd"]
        return {"action": action, "class": "R" if allowed else "I", "allowed": allowed,
                "reason": f"cap {grants['spend_cap_run_usd']} USD per run"}
    raise FactoryError("unknown_action", f"action must be one of {', '.join(ACTIONS + IDS)}")


def _show(args: argparse.Namespace, ctx: Context) -> dict:
    return {**table(ctx), "unattended": project.unattended(ctx)}


def _check(args: argparse.Namespace, ctx: Context) -> dict:
    return check(ctx, args.action, args.usd)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `authority show` and `authority check ACTION [--usd N]`."""
    parser = sub.add_parser("authority", help="standing authority: grants, caps and the fixed class-I list")
    auth_sub = parser.add_subparsers(dest="authority_command", required=True)
    show = auth_sub.add_parser("show", help="print the effective authority table")
    show.set_defaults(func=_show)
    chk = auth_sub.add_parser("check", help="classify one action and say whether the agent may take it")
    chk.add_argument("action", help=f"one of {', '.join(ACTIONS + IDS)}")
    chk.add_argument("--usd", type=float, help="spend: the amount in USD")
    chk.set_defaults(func=_check)
