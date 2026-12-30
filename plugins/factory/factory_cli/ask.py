"""The 5-line ask format (THEORY 5.5, AUTOPILOT-DESIGN 4.4): one shape for every ask and park.

Every ask, parked question and approval request has exactly these five lines, in this order:

    Action and target: <one action, on one named thing>
    Cost and time cap: <USD, minutes, or "none">
    Risk and undo: <what can go wrong; how to reverse it, or "cannot be undone">
    Default if no answer: <what the agent does, and when>
    Yes or no: <one line the director answers>

Each value is folded to one line, so text from a ticket cannot forge an extra line.
"""

from __future__ import annotations

import argparse
import re

from factory_cli import project
from factory_cli.common import Context, FactoryError

FIELDS = (
    ("action", "Action and target"),
    ("cost", "Cost and time cap"),
    ("risk", "Risk and undo"),
    ("default", "Default if no answer"),
    ("yes_no", "Yes or no"),
)
MAX_VALUE = 400
_SPACE = re.compile(r"\s+")
_EITHER_OR = re.compile(r"\beither\b|\bor\b(?!\s+not\b)", re.IGNORECASE)  # two decisions in one yes-or-no line


def one_line(value: str) -> str:
    """Collapse every run of whitespace, newlines included, to one space; cap the length."""
    text = _SPACE.sub(" ", str(value)).strip()
    return text if len(text) <= MAX_VALUE else text[: MAX_VALUE - 3] + "..."


def render(action: str, cost: str, risk: str, default: str, yes_no: str) -> str:
    """The five lines. Refuses an empty value: an ask without a default or a question is not an ask."""
    values = {"action": action, "cost": cost, "risk": risk, "default": default, "yes_no": yes_no}
    lines = []
    for key, label in FIELDS:
        text = one_line(values[key] or "")
        if not text:
            raise FactoryError("invalid_ask", f"the ask needs a value for '{label}'")
        lines.append(f"{label}: {text}")
    return "\n".join(lines)


def valid(text: str) -> bool:
    """True when text is exactly the five labelled, non-empty lines in order."""
    lines = str(text or "").split("\n")
    if len(lines) != len(FIELDS):
        return False
    for line, (_key, label) in zip(lines, FIELDS):
        prefix = f"{label}: "
        if not line.startswith(prefix) or not line[len(prefix):].strip():
            return False
    return True


def _handle(args: argparse.Namespace, ctx: object) -> dict:
    """The agent's own asks only: a kernel-built line may carry an id such as OR-12, so render() does not check."""
    del ctx
    if _EITHER_OR.search(one_line(args.yes_no or "")):
        raise FactoryError("invalid_ask", "the 'Yes or no' line offers a choice between options; ask one "
                           "question a yes or a no answers, and put the alternative in the default")
    return {"text": render(args.action, args.cost, args.risk, args.default, args.yes_no)}


def _record(args: argparse.Namespace, ctx: Context) -> dict:
    """Render, then park the named run with the five lines as its question. Unattended, an ask that
    parks nothing is refused: the rendered text alone reaches no one (live test, seeds 2 and 4)."""
    shown = _handle(args, ctx)
    if args.plan and (not args.ticket or one_line(args.action) != args.action.strip()):
        raise FactoryError("invalid_plan_approval", "--plan needs a ticket and the full one-line action without clipping")
    if args.ticket:
        from factory_cli import runs  # runs imports fuel, which imports this module
        if not args.session:
            raise FactoryError("invalid_ask", "--ticket needs --session, the session that holds the run's claim")
        record = runs.advance(ctx, runs._check_ticket(args.ticket), "parked", args.session, "factory ask",
                              shown["text"], plan=args.action if args.plan else None)
        if args.plan:
            shown["plan_request"] = record["plan_request"]
        return {**shown, "parked": True, "ticket": record["ticket"], "phase": record["phase"]}
    if project.unattended(ctx):
        raise FactoryError("ask_not_recorded", (
            "unattended, an ask that parks no run reaches no one; pass --ticket <id> --session <session> so "
            "the run is parked with these five lines as its question"))
    return {**shown, "parked": False}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `ask --action --cost --risk --default --yes-no`."""
    parser = sub.add_parser("ask", help="render one ask in the 5-line format, for a park question or an approval")
    parser.add_argument("--action", required=True, help="one action, on one named thing")
    parser.add_argument("--cost", required=True, help='USD, minutes, or "none"')
    parser.add_argument("--risk", required=True, help='what can go wrong and how to undo it, or "cannot be undone"')
    parser.add_argument("--default", required=True, help="what the agent does if no answer comes, and when")
    parser.add_argument("--yes-no", required=True, help="one line the director answers yes or no")
    parser.add_argument("--ticket", help="park this run with the ask as its question (required unattended)")
    parser.add_argument("--session", help="with --ticket: the session that holds the run's claim")
    parser.add_argument("--plan", action="store_true", help="request high-tier approval of the exact action")
    parser.set_defaults(func=_record)
