"""What the director reads when a run is sealed, including checks and numbered items for review.

Agents used to write this themselves: they quoted seal's summary and told it again in their own words, a median of 410 words a
change (H58). One text, made from the evidence of the last verdict, is the same in the session and in the pull request, and claims no
more than verify saw. A check that did not run is named, since nobody looked is not nothing found.
"""

from __future__ import annotations

import re

from factory_cli import assume, feature_select, findings, quick_suite, regress, review, runs, verify_scope, verify_shell
from factory_cli.common import Context
from factory_cli.verify_judge import SKIPPED, _earned

_LABEL = re.compile(r"\AAssumed(?: \([^)]*\))?:\s*")


def _heading(lines: list[dict]) -> str:
    """A limit can come from the director. Report the recorded categories without inferring who chose them."""
    groups = []
    for part, (label, _) in assume.PARTS.items():
        numbers = [row["n"] for row in lines if row["part"] == part]
        if numbers:
            name = {"assumptions": "Assumptions", "limits": "Limits"}.get(part, label)
            span = ", ".join(map(str, numbers))
            if len(numbers) > 1 and numbers[-1] - numbers[0] + 1 == len(numbers):
                span = f"{numbers[0]}–{numbers[-1]}"
            groups.append(f"{name} ({span})")
    return " · ".join(groups) + ". To change an item, give its number and the replacement."


def _evidence(record: dict) -> list[dict]:
    """The items of the last verdict. One recorded by hand (factory run verdict) may lack a key, and then says nothing."""
    for entry in reversed(record.get("history") or []):
        if entry.get("event") == "verdict":
            return [{**verify_shell.item("", "", "", ""), **item} for item in (entry.get("detail") or {}).get("evidence") or []]
    return []


def _partial(record: dict, evidence: list[dict]) -> tuple[bool, str]:
    """A numbered preservation claim already carries its own counts."""
    counts = runs.example_skips(record.get("ticket", ""), evidence)
    numbered = any(item["check"] == assume.SAME and item["result"] == "skipped" for item in evidence)
    return bool(counts), "" if numbered else assume.example_skips(counts)


def frozen_warning(record: dict) -> str:
    return _partial(record, _evidence(record))[1]


def checked(ctx: Context, record: dict) -> tuple[list[str], list[str]]:
    """What the last verdict saw and what it did not, in words for a person."""
    evidence = _evidence(record)
    passed = [item for item in evidence if item["result"] == "pass"]
    suite = verify_scope.commands(ctx, "test")
    whole = {item["command"] for item in passed if item["check"] == quick_suite.CHECK or item["check"] == "test" and item["command"] in suite}
    # A passing command can contain skipped tests. It says nothing about its siblings.
    earlier = sum(1 for item in passed if item["check"].startswith(regress.PREFIX) and item["command"])
    partial, warning = _partial(record, evidence)
    subject = "a check" if partial else "a test"
    seen = [f"{subject} fails without the change and passes with it"] if _earned(evidence) else []
    if suite and whole.issuperset(suite):  # every configured command ran whole and passed, not one of them
        seen.append("the whole test suite passes")
    else:
        seen += [f"{command} passes" for command in suite if command in whole]
        seen += ["the tests related to it pass"] * any(item["check"] == "test" and item["command"] not in whole for item in passed)
    if any(item["check"] == "change-test" and item.get("outside_test_paths") is True for item in passed):
        seen.append("a focused check passed outside the project test paths")
    if earlier:
        seen.append(f"{earlier} earlier example command{'s' if earlier > 1 else ''} passed")
    if any(item["check"] == "lint" for item in passed):
        seen.append("lint passes")
    unseen = [f"{item['command'] if len(suite) > 1 else 'the whole test suite'}, which {item['detail'].partition(',')[0]}" for item in evidence
              if item["check"] == quick_suite.CHECK and item["detail"].startswith(quick_suite.LATE)]
    unseen += [f"{item['command'] or item['check']}, " + ("a reviewer's test that could not be run" if item["check"].startswith(findings.PREFIX)
               else "which fails without this change too") for item in evidence if item["result"] == "inconclusive"]
    if warning:
        unseen.append(warning)
    skipped = sum(item[SKIPPED] for item in passed if item["check"] == "change-test" and type(item.get(SKIPPED)) is int)
    unseen += [f"{skipped} test{'s' * (skipped > 1)} of this change, which {'were' if skipped > 1 else 'was'} skipped"] * bool(skipped)
    # Retired, deferred and non-runnable examples have no command. Unbuilt work failed on both sides.
    missing = sorted({item["check"].removeprefix(regress.PREFIX) for item in evidence
                      if item["check"].startswith(regress.PREFIX) and item["result"] == "skipped"
                      and item["command"] and item["detail"] != regress.UNBUILT})
    if missing:
        names = [name if re.fullmatch(r"[A-Za-z0-9._-]{1,128}/examples/(?:accept|reject)[_-][A-Za-z0-9._-]{1,128}", name)
                 else "(see evidence)" for name in missing[:3]]
        rest = f" and {len(missing) - 3} more" if len(missing) > 3 else ""
        unseen.append(f"earlier examples skipped or empty for {', '.join(names)}{rest}")
    empty = sorted({item["check"].removeprefix(feature_select.PREFIX) for item in evidence
                    if item["result"] == "skipped" and item["command"] and item["check"].startswith(feature_select.PREFIX)})
    if empty:
        rest = f" and {len(empty) - 3} more" if len(empty) > 3 else ""
        unseen.append(f"feature tests skipped or absent for {', '.join(empty[:3])}{rest}")
    proven, unread = review.told(ctx, record, evidence)
    return seen + [proven] * bool(proven), unseen + [unread] * bool(unread)


def _checks(ctx: Context, record: dict) -> list[str]:
    seen, unseen = checked(ctx, record)
    return [f"{name}: {'; '.join(found)}." for name, found in (("Checked", seen), ("Not checked", unseen)) if found]


def text(ctx: Context, record: dict, where: str) -> str:
    """The lines for the session, ready to be said as they are; where says which branch holds the work."""
    said = _checks(ctx, record)
    said += [f"No test covers it: {entry['text']}." for entry in assume.instead_of_a_test(record)]
    if assume.missing(record):
        said.append("Not listed: the limits this change adds.")
    if assume.uncompared(record):
        said.append("Not compared: the earlier tests, because a test run did not finish.")
    lines = assume.lines(record)
    if lines:
        said.append(_heading(lines))
        for label, line in zip(assume.markers(lines), lines):
            item = assume.shown(line)
            if line["part"] == "assumptions":
                item = _LABEL.sub("", item)
            said.append(f"{label} {item}")
    return "\n".join([*said, where] if where else said)


def body(ctx: Context, record: dict, trailers: list[str]) -> str:
    """The same for a pull request, with nothing in it that GitHub acts on, and the trailers last."""
    checks = [part for line in _checks(ctx, record) for part in (assume.plain(line), "")]
    return "\n".join([*assume.paragraphs(record), *checks, *trailers])
