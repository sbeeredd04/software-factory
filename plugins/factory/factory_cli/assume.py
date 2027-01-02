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
import hashlib
import json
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


def _example_count(line: dict, key: str) -> int:
    count = line.get(key)
    return count if type(count) is int and count > 0 else 0


def example_skips(line: dict) -> str:
    """Keep the counts separate. The same test can be skipped on both revisions."""
    skipped = []
    for key, side in (("example_skips", "change"), ("base_example_skips", "base")):
        if count := _example_count(line, key):
            skipped.append(f"{count} test{'s' if count != 1 else ''} on the {side}")
    return "frozen examples skipped " + " and ".join(skipped) if skipped else ""


def instead_of_a_test(record: dict, check: str = UNTESTED) -> list[dict]:
    """What the last verdict says stands in for a test that fails without the change, as {at, text}; none when a test did."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == "verdict":
            return [{"at": entry.get("at", ""), "text": item["detail"],
                     **{key: item[key] for key in ("unconfirmed_examples", "example_skips", "base_example_skips")
                        if check == SAME and _example_count(item, key)}}
                    for item in (entry.get("detail") or {}).get("evidence") or []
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


def _fingerprint(entries: list[dict]) -> str:
    pairs = {(entry.get("type", ""), entry["text"]) for entry in entries}
    return hashlib.sha256(json.dumps(sorted(pairs)).encode()).hexdigest()


def _confirmed(rule: str, entries: list[dict]) -> bool:
    """A surviving duplicate cannot settle a correction with conflicting live successors."""
    from factory_cli import intent

    return bool(entries) and all(e.get("type") in intent.RULINGS and e["text"] == rule for e in entries)


def _live(ctx: Context, targets: set[str], entries: list[dict] | None = None, *,
          tickets: set[str] | None = None) -> dict[str, list[dict]]:
    from factory_cli import intent

    def origin(item: dict, *, carried: bool = False) -> bool:
        if tickets is None:
            return item.get("type") in intent.RULINGS and item.get("text") in targets
        # A carried target retains its type and text but has no branch-local author or ID.
        if item.get("type") != "decision" or not (carried or item.get("source") in ("developer", "prompt")):
            return False
        ticket, separator, _ = item["text"].partition(": ")
        return bool(separator and ticket in tickets)

    # Carry original words down explicit replacements. A proposal leaves its parent in force.
    origins = {}
    if entries is None:
        entries = intent.read_entries(ctx)
    # A superseded entry cannot be live. Move its words to the last successor
    # so a long sequence of corrections does not retain every earlier prefix.
    last = {old: row for row in entries if row.get("status") != "pending"
            for old in row.get("supersedes") or []} if tickets and len(tickets) > 1 else {}
    for entry in entries:
        if entry.get("status") == "pending":
            continue
        # A switch can carry the successor without the branch-local ID of its parent.
        words = {t["text"] for t in entry.get("replacement_targets", ())
                 if t["status"] == "active" and origin(t, carried=True)}
        for old in entry.get("supersedes") or []:
            if last.get(old) is entry and old in origins:
                inherited = origins.pop(old)
                if len(inherited) > len(words):
                    words, inherited = inherited, words
                words.update(inherited)
            else:
                words.update(origins.get(old, ()))
        if origin(entry):
            words.add(entry["text"])
        if words:
            origins[entry["id"]] = words
    found = {word: [] for word in targets}
    for entry in intent.current(entries)[0]:
        for word in origins.get(entry["id"], ()):
            found.setdefault(word, []).append(entry)
    return found


class ReviewLog:
    """One branch in a single goal review. Group successors by the original answer's ticket."""

    @classmethod
    def prepare(cls, ctx: Context, entries: list[dict], tickets: set[str]) -> ReviewLog | list[dict]:
        # Keep ambiguous or partial history on the original per-ticket lookup.
        if len({row["id"] for row in entries}) == len(entries):
            try:
                return cls(ctx, entries, tickets)
            except (TypeError, ValueError, RecursionError):
                pass
        return entries

    def __init__(self, ctx: Context, entries: list[dict], tickets: set[str]):
        self.entries = entries
        self.answers: dict[str, dict[str, list[dict]]] = {}
        for word, items in _live(ctx, set(), entries, tickets=tickets).items():
            self.answers.setdefault(word.partition(": ")[0], {})[word] = items


def _ruling_evidence(ctx: Context, record: dict, entries: list[dict] | ReviewLog | None = None) -> tuple[dict, dict[str, list[dict]]]:
    """Bind this run's corrections and direct answers by content, independent of branch IDs."""
    from factory_cli import intent

    last = {e["detail"]["text"]: (i, e["detail"]) for i, e in enumerate(record.get("history") or [])
            if e.get("event") == STRUCK}
    rules = {str(i): d["instead"] for i, d in last.values() if not d.get("ticket")}
    if entries is None:
        entries = intent.read_entries(ctx)
    source = entries.entries if isinstance(entries, ReviewLog) else entries
    found = _live(ctx, set(rules.values()), source) if rules else {}
    changed = any(not _confirmed(word, items) for word, items in found.items())
    rows = {i: found[word] for i, word in rules.items()}
    if ticket := record.get("ticket"):
        answers = (entries.answers.get(ticket, {}) if isinstance(entries, ReviewLog)
                   else _live(ctx, set(), source, tickets={ticket}))
        for word, items in answers.items():
            key = _fingerprint([{"type": "decision", "text": word}])
            rows["answer-" + key] = items
    if not rows:
        return {}, {}
    basis = {i: _fingerprint(items) for i, items in rows.items()}
    return {"ruling_basis": basis, "review_ruling": changed}, rows


def verification_basis(ctx: Context, record: dict) -> dict:
    """Only fingerprints and the review flag travel with the run."""
    evidence = _ruling_evidence(ctx, record)[0]
    history = record.get("history") or []
    began = _began(history)
    if began >= 0:
        prior = runs._detail(history[began]).get("ruling_basis", {})
        if repeated_answer_check(record) or any(
                i.startswith("answer-") and prior[i] != value
                for i, value in evidence.get("ruling_basis", {}).items() if i in prior):
            evidence["review_ruling"] = True
            evidence["answer_changed"] = True
    return evidence


def _began(history: list) -> int:
    return max((i for i, entry in enumerate(history[:max(runs._last_pass(history), 0)]) if entry.get("phase") == "verify"
                and entry.get("event") in ("advanced", VERIFYING)), default=-1)


def after_switch(ctx: Context, record: dict, *, rework: bool) -> str | None:
    """Only a live replacement on a clean destination predicts another verification."""
    from factory_cli import intent

    history = record.get("history") or []
    began = _began(history)
    basis = runs._detail(history[began]).get("ruling_basis") if began >= 0 else None
    if not basis:
        return None
    if rework:
        return "review"  # This checkout can still hold the answer that preceded a corrected pass.
    try:
        entries = intent.branch_entries(ctx, record["branch"])
        if entries is None:
            return "review"
        evidence, live = _ruling_evidence(ctx, record, entries)
        now = evidence.get("ruling_basis", {})
        changed = [key for key, value in basis.items() if now.get(key) != value]
        for key in changed:
            choices = {(item["type"], item["text"]) for item in live.get(key, ())}
            if len(choices) != 1 or next(iter(choices))[0] not in intent.RULINGS:
                return "review"
        if changed:
            return "verify"
    except (FactoryError, OSError, ValueError, TypeError, LookupError, RecursionError):
        return "review"
    return None


def repeated_answer_check(record: dict) -> bool:
    """An unchanged replay does not show that the check exercised the replacement."""
    history = record.get("history") or []
    began = _began(history)
    if began < 0 or not runs._detail(history[began]).get("answer_changed"):
        return False
    previous = runs._last_pass(history[:began])
    if previous < 0:
        return False
    old = runs._detail(history[previous]).get("binding") or {}
    new = runs._detail(history[runs._last_pass(history)]).get("binding") or {}
    return bool(old.get("tree")) and all(old.get(k) == new.get(k) for k in ("tree", "lock", "checks"))


def review_hint(record: dict) -> str:
    """Even a fresh pass can repeat an obsolete example."""
    history = record.get("history") or []
    began = _began(history)
    if began >= 0 and runs._detail(history[began]).get("review_ruling"):
        return "Before finishing, confirm a check distinguishes the current decision from the old one (factory intent show)"
    return ""


def _outstanding(record: dict, ctx: Context | None, *, review: bool = False,
                 source: list[dict] | ReviewLog | None = None) -> list[tuple[str | None, list[dict], str | None]]:
    """A correction made or replaced since the latest pass began needs another pass on this ticket."""
    history = record.get("history") or []
    began = _began(history)
    basis = runs._detail(history[began]).get("ruling_basis") if began >= 0 else None
    changed, entries = set(), {}
    if (basis or review) and ctx:
        try:
            evidence, entries = _ruling_evidence(ctx, record, source)
            now = evidence.get("ruling_basis", {})
        except (FactoryError, OSError, ValueError, TypeError, RecursionError):
            now = {}
        if review and runs._last_pass(history) < 0:
            # Before a pass, each answer key fingerprints its original ruling. Use it for advice only.
            basis = {i: i.removeprefix("answer-") for i in entries if i.startswith("answer-")}
        changed = {i for i, value in (basis or {}).items() if value != now.get(i)}
    # Another active entry can repeat the old words. A replaced correction still needs review.
    last = {e["detail"]["text"]: (i, e["detail"]) for i, e in enumerate(history)
            if (i > began or str(i) in changed) and e.get("event") == STRUCK}
    result = [(detail["instead"] if i > began else None, entries.get(str(i), []), (basis or {}).get(str(i)))
              for i, detail in last.values() if not detail.get("ticket")]
    # An older pass without an answer snapshot cannot date a replacement.
    result.extend((None, entries[i], basis[i]) for i in sorted(changed)
                  if i.startswith("answer-") and entries.get(i))
    return result


def unheld(record: dict, ctx: Context | None = None) -> list[str | None]:
    return [rule for rule, _, _ in _outstanding(record, ctx)]


def replacement_rulings(ctx: Context, record: dict, source: list[dict] | ReviewLog | None = None) -> list[dict]:
    """Show every live alternative for changed corrections, without choosing between them."""
    from factory_cli import intent

    found = {}
    for rule, entries, verified in _outstanding(record, ctx, review=True, source=source):
        candidates = [entry for entry in entries if entry.get("type") in intent.RULINGS]
        # A note can change the evidence without changing the verified rulings.
        if verified and _fingerprint(candidates) == verified:
            continue
        if any(entry["text"] != rule for entry in candidates):
            for entry in candidates:
                found[entry["id"]] = {key: entry[key] for key in ("id", "type", "text")}
    return list(found.values())


def rework(ctx: Context | None, record: dict, verb: str) -> str:
    """A strike still needs a pass. Only quote rules this checkout can confirm by words and kind."""
    rules = unheld(record, ctx)
    targets = {rule for rule in rules if rule}
    try:
        live = _live(ctx, targets) if ctx and targets else {}
    except (FactoryError, OSError, ValueError, TypeError, RecursionError):
        live = {}
    held = [rule for rule in rules if rule and _confirmed(rule, live.get(rule, []))]
    steps = []
    if len(held) != len(rules):
        steps.append("check factory intent show for the current decision before editing and test a case where the rules differ")
    if held:
        steps.append(f"{verb} ({'; '.join(held)})")
    return ", then ".join(steps)


def waiting(ctx: Context | None, record: dict) -> str:
    """What to do first while a struck line waits for a pass; empty when none does."""
    action = rework(ctx, record, "hold what holds instead")
    return (f"a correction changed since verification began. {action}, then run factory verify "
            f"{record.get('ticket')} again") if action else ""


def refuse_struck(ctx: Context, record: dict) -> None:
    """Refuse while a struck line waits for a pass, as an open finding does (findings.refuse_open)."""
    if message := waiting(ctx, record):
        raise FactoryError("struck_line", message)


def _kept(record: dict, part: str, entries: list[dict]) -> list[dict]:
    """The entries with the struck lines of the part's earlier lists, each at its old place. A list is made again after every
    verdict, and the rework takes a struck limit out of it; the line still keeps its number."""
    gone, said = struck(record), list(entries)
    for entry in record.get("history") or []:
        for place, text in enumerate((entry.get("detail") or {}).get(part) or [] if entry.get("event") == part else []):
            if text in gone and text not in [line["text"] for line in said]:
                said.insert(place, {"at": entry.get("at", ""), "text": text})
    return said


def _numbers(record: dict) -> dict[tuple[str, str], int]:
    """Reserve numbers in first-seen order, even for lists replaced before a report."""
    numbers: dict[tuple[str, str], int] = {}
    start = record.get("numbered_from")
    if start is None:
        return numbers
    history = record.get("history") or []
    if start:
        prior = {"history": history[:start]}
        for part, entries in _parts(prior).items():
            for line in _kept(prior, part, entries):
                numbers[part, line["text"]] = len(numbers) + 1
    for entry in history[start:]:
        event, detail = entry.get("event"), runs._detail(entry)
        if event == EVENT and detail.get("text"):
            previous = ("assumptions", detail.get("instead"))
            n = numbers.pop(previous, len(numbers) + 1)
            numbers.setdefault(("assumptions", detail["text"]), n)
        elif event in (LIMITS, OVERTURNED):
            for text in detail.get(event) or []:
                numbers.setdefault((event, text), len(numbers) + 1)
        elif event == "verdict":
            for line in instead_of_a_test({"history": [entry]}, SAME):
                numbers.setdefault(("same_behaviour", line["text"]), len(numbers) + 1)
    return numbers


def lines(record: dict) -> list[dict]:
    """Group decisions as the report shows them. A removed line leaves its number unused."""
    gone, numbers = struck(record), _numbers(record)
    result = []
    for part, entries in _parts(record).items():
        group = []
        for entry in _kept(record, part, entries):
            text = entry["text"]
            n = numbers.setdefault((part, text), len(numbers) + 1)
            group.append({"n": n, **entry, "part": part, **({"struck": gone[text]} if text in gone else {})})
        result.extend(sorted(group, key=lambda line: line["n"]))
    return result


def shown(line: dict) -> str:
    """A strike records a past decision. A later intent entry can replace it without changing the run's history."""
    said = f"{line['text'].rstrip('.')} (before: {line['was'].rstrip('.')})" if "was" in line else line["text"]
    # Numbering and corrections still refer to the original claim, including its command.
    if line.get("part") == "same_behaviour":
        gaps = []
        if count := _example_count(line, "unconfirmed_examples"):
            gaps.append(f"{count} frozen example{'s' if count != 1 else ''} lacked a passing test summary on at least one revision")
        if skipped := example_skips(line):
            gaps.append(skipped.capitalize())
        if gaps:
            said = "preservation uncertain. " + ". ".join(gaps)
    if "struck" not in line:
        return said
    return f"{said.rstrip('.')} (struck in favor of “{line['struck'].rstrip('.')}” at the time)"


def sentence(record: dict) -> str:
    """What seal's summary says; empty when the run decided nothing alone."""
    said = ""
    numbered = lines(record)
    for part, (name, _) in PARTS.items():
        found = [f"{line['n']}. {shown(line).rstrip('.')}" for line in numbered if line["part"] == part]
        if part == LIMITS and missing(record):
            said += f" {name}: not listed."
            name = "Previous limits"  # struck lines keep their numbers across verdicts
        if part == OVERTURNED and uncompared(record):
            if found:
                said += " Earlier test comparison incomplete."
            else:
                found = ["not compared"]
        said += f" {name}: {'; '.join(found)}." if found else ""
    return said + (" The director changes one by striking its number." if numbered else "")


def plain(text: str) -> str:
    """The words as they are, with nothing GitHub acts on: no markup, nobody named, no issue linked or closed (a
    zero-width space breaks those, as Renovate's release notes do), and no home folder."""
    words = _HOME.sub(r"\1~", text.replace(str(Path.home()), "~"))
    return _LINKS.sub(lambda match: f"{match[0]}&#8203;", _MARKUP.sub(r"\\\1", words))


def markers(group: list[dict]) -> list[str]:
    """Markdown renumbers ordered lists. Keep the actual references if the rows skip or change order."""
    if group and any(row["n"] != n for n, row in enumerate(group, group[0]["n"])):
        return [f"- **{row['n']}.**" for row in group]
    return [f"{row['n']}." for row in group]


def paragraphs(record: dict) -> list[str]:
    """The lines a pull request body opens with; none when the run decided nothing alone."""
    body: list[str] = []
    numbered = lines(record)
    for part, (_, name) in PARTS.items():
        group = [line for line in numbered if line["part"] == part]
        found = [f"{label} {plain(shown(line))}" for label, line in zip(markers(group), group)]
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
        raise FactoryError("already_struck", f"the director struck number {number}. Check factory intent show for the current decision")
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
