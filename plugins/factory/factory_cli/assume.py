"""`factory assume`: record an assumption on a run instead of ending a turn on a question (paper 8).

The assumption goes in the run's history as an `assumption` event. Three places show it to the
director, whose reading of the list stands in for the question: the summary of seal's report, the
body of the pull request `land --remote` opens, and `factory assumed`, which lists every run's. Each
line has a number, and `factory strike` (strike.py) takes a line back by that number.
Class-I actions are never assumed: they are asked (factory authority show).

The words come on stdin: in double quotes on the command line a shell would run what stands between
backticks, and its output would be published. Several choices go in one call, a line `- <choice>` each.
A choice that a later one overturns is said again with `--instead N`: the new words take its place and its number. In 8 of 60 lists of
the lab a line did not hold any more, because a list could only grow.

With `--limits` it records the limits the change adds and keeps, found by the `factory:limits` reader:
a refusal, a cap or a fixed choice nobody asked for is an assumption too, listed under its own name
(pending director sign-off). A list replaces the last one whole, since a limit can be taken out
again, and it stands until the next verdict, since the change may have lost a limit by then.
Verify adds two parts itself: the earlier tests the change overturns (overturned.py), and what stands in for a test when the
agent says that nobody will notice the change (proof.py).
"""

from __future__ import annotations

import argparse
import re
from datetime import timezone
from pathlib import Path

from factory_cli import ask, runs
from factory_cli.common import Context, FactoryError, given, parse_time

EVENT = "assumption"
REPORTED = "report"  # seal showed the list to the director (seal.py)
LIMITS = "limits"
STRUCK = "struck"  # the director took a line back (strike.py)
VERIFYING = "verifying"  # verify began again on a run that an earlier one had left in phase verify
DUE = "limits_due"  # verify asked for a list of limits
NONE = "none"  # said, not left out: a forgotten list must not empty the last one
OVERTURNED = "overturned"  # the earlier tests that no longer hold, listed by verify (overturned.py)
UNTESTED, SAME = "discriminate", "same-behaviour"  # verify's checks that say what stands in for a test of the change (proof.py)
# Each part of what a run decided alone, in the order the report numbers it: its name in seal's summary and in a pull request
PARTS = {
    "assumptions": ("Assumed", "Assumed, instead of asking:"),
    "limits": ("Limits added", "Limits this change adds:"),
    "overturned": ("Earlier tests overturned", "Earlier tests this change overturns:"),
    "same_behaviour": ("Said to keep the behaviour", "Said to keep the behaviour as it is:"),
}
_MARKUP = re.compile(r"([\\`*_\[\]<>~|$&])")
_LINKS = re.compile(r"@|#|\bGH-(?=\d)|:(?=//)")
_EVIDENCE = re.compile(r"\bbecause\b|[(;]")  # what stands behind it says what a pick rests on: ", because I12", "(guess)"
_HOME = re.compile(r"(^|[^\w.~/-]|://\w*|/mnt/\w)/(?:Users|home)/[^/\s]+")  # not a folder of the project's own


def _assumptions(record: dict) -> list[dict]:
    """The run's assumptions as {at, text}: each text once, in the order recorded. One said again (`--instead`) keeps its place, and
    `was` holds the words that a report has shown."""
    found: list[dict] = []
    for entry in record.get("history") or []:
        if entry.get("event") == REPORTED:
            found = [{**line, "told": line["text"]} for line in found]
        detail = (entry.get("detail") or {}) if entry.get("event") == EVENT else {}
        text, known = detail.get("text"), [line["text"] for line in found]
        if not text or text in known:
            continue
        line = {"at": entry.get("at", ""), "text": text}
        if detail.get("instead") in known:
            place = known.index(detail["instead"])
            found[place] = {**found[place], **line}
        else:
            found.append(line)
    return [{"at": line["at"], "text": line["text"], **({"was": line["told"]} if line.get("told", line["text"]) != line["text"] else {})}
            for line in found]


def _list(record: dict, event: str) -> tuple[list[dict], bool]:
    """The run's latest list of this name as {at, text}, and whether it still stands: no verdict came after it."""
    stands = True
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == event:
            return [{"at": entry.get("at", ""), "text": text} for text in (entry.get("detail") or {}).get(event) or []], stands
        stands = stands and entry.get("event") != "verdict"
    return [], stands


def instead_of_a_test(record: dict, check: str = UNTESTED) -> list[dict]:
    """What the last verdict says stands in for a test that fails without the change, as {at, text}; none when a test did."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == "verdict":
            return [{"at": entry.get("at", ""), "text": item["detail"]} for item in (entry.get("detail") or {}).get("evidence") or []
                    if item.get("check") == check and item.get("result") == "skipped"]
    return []


def _parts(record: dict) -> dict[str, list[dict]]:
    """Each part of PARTS as {at, text}; a list counts while it stands."""
    parts = {"assumptions": _assumptions(record)}
    for event in (LIMITS, OVERTURNED):
        found, stands = _list(record, event)
        parts[event] = found if stands else []
    return {**parts, "same_behaviour": instead_of_a_test(record, SAME)}


def missing(record: dict) -> bool:
    """True when verify asked for a list of limits with its last verdict and none was recorded since."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") in (DUE, LIMITS, "verdict"):
            return entry["event"] == DUE
    return False


def uncompared(record: dict) -> bool:
    """True when verify could not compare the earlier tests with the change at its last verdict."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") in (OVERTURNED, "verdict"):
            return (entry.get("detail") or {}).get("compared") is False
    return False


def outdated(record: dict) -> bool:
    """True when the latest list names a limit and a verdict came after it: a new list is due."""
    found, stands = _list(record, LIMITS)
    return bool(found) and not stands


def texts(record: dict, part: str = "assumptions") -> list[str]:
    return [entry["text"] for entry in _parts(record)[part]]


def struck(record: dict | None, since: str = "") -> dict[str, str]:
    """{line: the rule that holds instead} for the lines the director struck; a line struck again has the last rule."""
    return {entry["detail"]["text"]: entry["detail"]["instead"] for entry in (record or {}).get("history") or []
            if entry.get("event") == STRUCK and entry.get("at", "") >= since}


def unheld(record: dict) -> list[str]:
    """The rules of the lines struck since the verify of the latest pass began: nobody has checked yet that the change holds
    them. A line struck while the checks run is one of them, since they may have read the code before. A line whose rework
    went to a follow-up ticket (strike.py) is none: that ticket's run answers for it. Struck again, a line counts as last struck."""
    history = record.get("history") or []
    began = max((i for i, entry in enumerate(history[:max(runs._last_pass(history), 0)]) if entry.get("phase") == "verify"
                 and entry.get("event") in ("advanced", VERIFYING)), default=-1)
    last = {entry["detail"]["text"]: entry["detail"] for entry in history[began + 1:] if entry.get("event") == STRUCK}
    return [detail["instead"] for detail in last.values() if not detail.get("ticket")]


def waiting(record: dict) -> str:
    """What to do first while a struck line waits for a pass; empty when none does."""
    late = "; ".join(unheld(record))
    return (f"the director struck a line since the last verify began; hold what holds instead ({late}), commit and run factory verify "
            f"{record.get('ticket')} again") if late else ""


def refuse_struck(record: dict) -> None:
    """Refuse while a struck line waits for a pass, as an open finding does (findings.refuse_open)."""
    if waiting(record):
        raise FactoryError("struck_line", waiting(record))


def _kept(record: dict, part: str, entries: list[dict]) -> list[dict]:
    """The entries with the struck lines of the part's earlier lists, each at its old place. A list is made again after every
    verdict, and the rework takes a struck limit out of it; the line still keeps its number."""
    gone, said = struck(record), list(entries)
    for entry in record.get("history") or []:
        for place, text in enumerate((entry.get("detail") or {}).get(part) or [] if entry.get("event") == part else []):
            if text in gone and text not in [line["text"] for line in said]:
                said.insert(place, {"at": entry.get("at", ""), "text": text})
    return said


def lines(record: dict) -> list[dict]:
    """What the run decided alone as {n, at, text, part}, numbered as the report shows it, in the order of PARTS. A line the
    director struck also says what holds instead."""
    gone = struck(record)
    said = [(entry, part) for part, entries in _parts(record).items() for entry in _kept(record, part, entries)]
    return [{"n": n, **entry, "part": part, **({"struck": gone[entry["text"]]} if entry["text"] in gone else {})}
            for n, (entry, part) in enumerate(said, 1)]


def shown(line: dict) -> str:
    """A line as the director reads it. A struck one keeps its place and its number, and says what holds instead; one that a report
    had shown in other words says those too."""
    said = f"{line['text'].rstrip('.')} (before: {line['was'].rstrip('.')})" if "was" in line else line["text"]
    if "struck" not in line:
        return said
    return f"{said.rstrip('.')} (struck; what holds instead: {line['struck'].rstrip('.')})"


def sentence(record: dict) -> str:
    """What seal's summary says; empty when the run decided nothing alone."""
    said, unseen = "", {"limits": missing(record) and "not listed", "overturned": uncompared(record) and "not compared"}
    for part, (name, _) in PARTS.items():
        found = [f"{line['n']}. {shown(line).rstrip('.')}" for line in lines(record) if line["part"] == part]
        if not found and unseen.get(part):
            found = [unseen[part]]  # nobody looked is not nothing found
        said += f" {name}: {'; '.join(found)}." if found else ""
    return said + (" The director changes one by striking its number." if lines(record) else "")


def plain(text: str) -> str:
    """The words as they are, with nothing GitHub acts on: no markup, nobody named, no issue linked or closed (a
    zero-width space breaks those, as Renovate's release notes do), and no home folder."""
    words = _HOME.sub(r"\1~", text.replace(str(Path.home()), "~"))
    return _LINKS.sub(lambda match: f"{match[0]}&#8203;", _MARKUP.sub(r"\\\1", words))


def paragraphs(record: dict) -> list[str]:
    """The lines a pull request body opens with; none when the run decided nothing alone."""
    body: list[str] = []
    for part, (_, name) in PARTS.items():
        found = [f"{line['n']}. {plain(shown(line))}" for line in lines(record) if line["part"] == part]
        body += [name, "", *found, ""] if found else []
    body += ["The director changes one by striking its number, in a review or in a session.", ""] if body else []
    body += ["Limits this change adds: not listed. Verify asked for the list and none was recorded.", ""] * missing(record)
    body += [part for said in instead_of_a_test(record) for part in (f"No test covers this change: {plain(said['text'])}.", "")]
    return body + ["Earlier tests this change overturns: not compared, because a test run did not finish.", ""] * uncompared(record)


def _listed(words: str) -> list[str]:
    """One limit a line, each once; a dash in front keeps a line from looking like a command."""
    lines = [ask.one_line(line.strip().removeprefix("- ")) for line in words.split("\n")]
    found = [line for line in dict.fromkeys(lines) if line]
    if not found:
        raise FactoryError("empty_list", f"--limits reads the list on stdin, one limit a line; '{NONE}' says there is none")
    return [] if found == [NONE] else found


def _choices(words: str) -> list[str]:
    """One choice for each line that starts with a dash, with the lines that carry it on; without a dash, one choice."""
    found: list[str] = []
    for line in filter(None, (line.strip() for line in words.split("\n"))):
        if line.startswith("- ") or not found:
            found.append(line.removeprefix("- "))
        else:
            found[-1] += f" {line}"
    return [text for text in map(ask.one_line, found) if text]


def _in_place(ctx: Context, ticket: str, number: int, choices: list[str]) -> dict:
    """The event that says assumption `number` again, in the words that hold now."""
    said = lines(runs.load(ctx, ticket) or {})
    line = next((line for line in said if line["n"] == number and line["part"] == "assumptions"), None)
    if line is None:
        listed = "; ".join(f"{line['n']}. {line['text']}" for line in said if line["part"] == "assumptions") or "nothing"
        raise FactoryError("no_such_line", f"{ticket} assumes no number {number}; it assumes: {listed}")
    if "struck" in line:
        raise FactoryError("already_struck", f"the director struck number {number}; what holds instead stands on the run: {line['struck']}")
    if len(choices) != 1 or choices[0] in [other["text"] for other in said]:
        raise FactoryError("invalid_assumption", f"--instead {number} takes one choice on standard input, in words that no other line has")
    return {"text": choices[0], "instead": line["text"]}


def _assume(args: argparse.Namespace, ctx: Context) -> dict:
    if args.limits and args.instead is not None:
        raise FactoryError("invalid_assumption", "--instead is for one assumption; the list of limits is given again as a whole")
    if args.limits:
        events = [(LIMITS, {"limits": _listed(given())})]
    elif args.instead is not None:
        choices = _choices(given() if args.text is None else args.text)
        events = [(EVENT, _in_place(ctx, runs._check_ticket(args.ticket), args.instead, choices))]
    else:
        events = [(EVENT, {"text": text}) for text in _choices(given() if args.text is None else args.text)]
        if not events:
            raise FactoryError("invalid_assumption", f"give the assumption on standard input: factory assume {args.ticket} "
                               f"--session {args.session} <<'TEXT', the words on the next line, then TEXT")
    for event, detail in events:
        record = runs.log_event(ctx, runs._check_ticket(args.ticket), args.session, event, detail)
    return {"ticket": args.ticket, "assumptions": texts(record), "limits": texts(record, "limits")}


def _rests_on(line: dict) -> str:
    """What a line rests on: its part, and for a pick the words of its evidence (factory:start, step 2)."""
    if line["part"] != "assumptions":
        return line["part"]
    evidence = " ".join(_EVIDENCE.split(line["text"])[1:])
    if re.search(r"\bguess", evidence, re.IGNORECASE):
        return "guesses"
    return "on_entries" if re.search(r"\bI\d+\b", evidence) else "unmarked"


def tally(said: list[dict]) -> dict[str, dict[str, int]]:
    """{what the lines rest on: {lines, struck}}. What the director takes back is the one measure of whether the runs decide
    as they would: a guess may be wrong, a pick that rests on what they have said should not."""
    found: dict[str, dict[str, int]] = {}
    for line in said:
        count = found.setdefault(_rests_on(line), {"lines": 0, "struck": 0})
        count["lines"] += 1
        count["struck"] += "struck" in line
    return found


def _since(value: str | None) -> str:
    """A day or a time as the Z timestamp the history uses, so the two compare as text."""
    if not value:
        return ""
    try:
        moment = parse_time(value if "T" in value else f"{value}T00:00:00Z")
        moment = moment.replace(tzinfo=timezone.utc) if moment.tzinfo is None else moment.astimezone(timezone.utc)
    except (ValueError, OverflowError) as exc:
        raise FactoryError("invalid_since", f"--since takes a day (2026-01-31) or a time, UTC unless it names an "
                           f"offset, not {value!r}") from exc
    return moment.strftime("%Y-%m-%dT%H:%M:%SZ")


def _assumed(args: argparse.Namespace, ctx: Context) -> dict:
    since, found, said = _since(args.since), [], []
    for record in runs.list_runs(ctx):
        recent = [line for line in lines(record) if line["at"] >= since]
        said += recent
        parts = {part: [{key: value for key, value in line.items() if key != "part"} for line in recent if line["part"] == part]
                 for part in PARTS}
        if recent:
            found.append({"ticket": record["ticket"], "phase": record["phase"], **parts})
    latest_first = sorted(found, key=lambda run: max(line["at"] for part in PARTS for line in run[part]), reverse=True)
    return {"runs": latest_first, "tally": tally(said)}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `assume ID --session S [--instead N] [--text T | --limits]` and `assumed [--since T]`."""
    parser = sub.add_parser("assume", help="record an assumption, read from stdin, on a run instead of ending the turn on a question")
    parser.add_argument("ticket")
    parser.add_argument("--session", required=True, help="the claiming session id")
    what = parser.add_mutually_exclusive_group()
    what.add_argument("--text", help="the assumption, fit for a pull request, when it is not on stdin; in double quotes a "
                                     "shell runs what stands between backticks")
    what.add_argument("--limits", action="store_true",
                      help="read from stdin the limits the change adds and keeps, a line each: what it refuses, caps or "
                           "decides, and the file; the list replaces the last one, 'none' empties it")
    parser.add_argument("--instead", type=int, metavar="N", help="the assumption takes the place of number N, which does not hold any more")
    parser.set_defaults(func=_assume)
    listing = sub.add_parser("assumed", help="what the runs assumed instead of asking, the limits they added and the earlier tests "
                             "they overturned, the latest first")
    listing.add_argument("--since", metavar="TIME", help="only from this day (2026-01-31) or time on, UTC unless it names an offset")
    listing.set_defaults(func=_assumed)
