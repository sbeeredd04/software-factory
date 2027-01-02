"""Review findings that block only when the kernel reproduces them (pending director sign-off).

A model reviewer's finding counts only when it comes from a fresh session, one that never held
the run's claim, and names a command whose rerun by the kernel fails on the change. Every
finding is recorded as a `finding` event; one that does not reproduce is logged, not blocking.

Findings are filed at integrate, after a pass, and the tree stays as it passed: several reviewers can read it side by side. Once
they are done, `factory review` asks the old code about all that is proven (review.py), and what blocks moves the run back to
build without spending an attempt. Verify reruns each blocking finding as a `finding N` item, so the run passes again only once
the command passes on the change, and land refuses a finding that blocks, or that nobody has settled, newer than the last pass.
A test can ask for more than its fault: an example that the repair rightly took out of the documentation, one way of several, the
opposite of another test. Then nothing the builder does ends it, and only another fresh reviewer can take the finding back (withdraw).
"Fresh" is the session id the reviewer gives; the kernel cannot see who wrote the patch.
"""

from __future__ import annotations

import argparse
import contextlib
import os
import re
import shlex
import tempfile
from collections.abc import Iterator
from pathlib import Path

from factory_cli import binding, facts, fair_base, leftovers, override_checks, planted, profile, retire, runs, tally
from factory_cli.common import Context, FactoryError, atomic_write, file_lock, git_names, read_json, temporary_folders, write_json
from factory_cli.verify_shell import clip, item, run_shell

PREFIX = "finding "
PROVEN, SETTLED = "proven", "settled"  # it fails on the change; the event that says what the old code made of it (review.settle)
KEPT = 200_000  # bytes of a test file that the kernel keeps with a finding
REASONS, REASON = 40, 300  # lines of a failure, and characters of a line, that the record keeps
_PYTEST = re.compile(r"^[E>]  +.*$", re.M)  # the line that failed, and with which values
# Of any other runner: the stack, the code it shows and the counts, which say nothing of the fault.
_BESIDE = re.compile(r"\s*(?:at |File \"|>? ?\d+ \||\^|Ran \d|Tests?:|Test Suites:|Test Files |Snapshots:|Start at |PASS |ok )")
# Differs between two runs of the same fault: an address, pytest's folder, the line in a file, a time.
_VARIES = re.compile(r"0x[0-9a-f]+|\bpytest-\d+|\.\w+:\d+(?::\d+)?|\b\d+(?:\.\d+)? ?(?:ms|s|sec|seconds)\b", re.I)


def authors(record: dict) -> set[str]:
    """Every session that ever held the run's claim, from the claim events and the live claim."""
    found = {(entry.get("detail") or {}).get("session") for entry in record.get("history") or []
             if entry.get("event") in ("claimed", "renewed", "taken_over") and isinstance(entry.get("detail"), dict)}
    found.add((record.get("claim") or {}).get("session"))
    return {session for session in found if session}


def recorded(record: dict) -> list[tuple[int, dict]]:
    """(its place in the history, the finding) for each, with the status that the old code gave it since."""
    history = record.get("history") or []
    settled = {n: status for entry in history if entry.get("event") == SETTLED for status, numbers in entry["detail"].items() for n in numbers}
    # A file already in the verified patch is product input, even in a legacy review snapshot.
    result, loose = [], ()
    for index, entry in enumerate(history):
        detail = entry.get("detail")
        if not isinstance(detail, dict):
            continue
        if entry.get("event") == "verdict" and detail.get("verdict") == "pass":
            loose = (detail.get("binding") or {}).get("loose", ())
        if entry.get("event") == "finding":
            result.append((index, {**detail, "_loose": loose, "status": settled.get(detail.get("n"), detail.get("status"))}))
    return result


def open_ones(record: dict, status: str, after: int = -1) -> list[dict]:
    """The findings with this status, less those that a ruling or another reviewer took out: all of them, or those recorded after a
    place in the history."""
    gone = retire.overruled(record)
    return [detail for at, detail in recorded(record) if at > after and detail["status"] == status and detail["n"] not in gone]


def _reproduced(out: dict) -> bool:
    return (out["result"] == "fail" and out.get("code") not in (126, 127)
            and not planted._INVALID.search(out.get("output", "") or ""))


def _reasons(out: dict) -> list[str]:
    """What a failing run says went wrong."""
    output = out.get("output", "") or ""
    lines = _PYTEST.findall(output)
    if not any(line.startswith("E") for line in lines):
        lines = [line for line in output.splitlines() if not _BESIDE.match(line)]
    return list(dict.fromkeys(_VARIES.sub("", line).strip()[:REASON] for line in lines))


def on_old_code(detail: dict, out: dict) -> str:
    """What the run of a proven finding on the old code makes of it. The same failure there is pre-existing. Another one shows nothing:
    what is new is missing there, so a test of it fails on the old code whatever it says."""
    return "pre-existing" if _reproduced(out) and set(detail["why"]) <= set(_reasons(out)) else "blocking"


def _discovery(words: list[str]) -> tuple[str, str] | None:
    """One named Python file in a separate unittest discovery folder. Never walk a reviewer's folder."""
    if not words or words[0] not in ("python", "python3") or ("-m", "unittest") not in zip(words, words[1:]):
        return None
    options, named = facts.unittest_selection(words)
    if named[:1] != ["discover"] or "top" in options or len(named) > 3:
        return None
    start, pattern = [*named[1:3], "", ""][:2]
    folder = options.get("start") or start
    name = options.get("pattern") or pattern
    if folder and name.endswith(".py") and name[:-3].isidentifier():
        return folder, name
    return None


def _metadata(name: str) -> bool:
    return any(part.casefold() in (".git", ".factory") for part in Path(name).parts)


def _tests(ctx: Context, command: str, newer: list[str]) -> dict[str, str]:
    """{path: text} of what a finding brings along: the files newer than the pass in the project, and those its command names there
    that git does not track, or in a temporary folder. The builder, the reviewer or a clean-up of the machine can remove them. A
    file elsewhere is somebody's own: the kernel never writes to it."""
    project, home, temps = ctx.project.resolve(), ctx.state.parent.resolve(), set(temporary_folders())
    names = set(newer)
    words = shlex.split(command)
    discovery = _discovery(words)
    if discovery:
        # Discovery patterns refer to the start directory. They are never pytest node IDs.
        path = ctx.project.joinpath(*discovery)
        paths = [] if path.is_symlink() or path.parent.is_symlink() else [path]
    else:
        paths = [Path(word.partition("::")[0]) for word in words]
    for path in paths:
        if (ctx.project / path).is_file():
            real = (ctx.project / path).resolve()
            if project in real.parents:
                inside = real.relative_to(project).as_posix()
                names |= {inside} - set(git_names(ctx.project, "ls-files", "-z", "--", f":(literal){inside}"))
            elif temps & set(real.parents) and home not in real.parents:
                names.add(str(path))
    found = {}
    for name in names:
        if _metadata(name):
            continue
        with contextlib.suppress(OSError, UnicodeDecodeError):
            if (ctx.project / name).stat().st_size <= KEPT:
                found[name] = (ctx.project / name).read_text(encoding="utf-8")
    return found


def _kept(ctx: Context, ticket: str, number: int) -> Path:
    return runs.runs_dir(ctx) / "findings" / f"{ticket}-{number}.json"


def _unrepeatable() -> FactoryError:
    return FactoryError("unrepeatable_finding", "Cannot replay the same discovery failure from the named test. "
                        "Use a self-contained test file in a fresh temporary directory.")


@contextlib.contextmanager
def _isolated(command: str, source: str) -> Iterator[str]:
    """Use a fresh start directory even if the original name has since been reused."""
    words = shlex.split(command)
    folder, name = _discovery(words)
    with tempfile.TemporaryDirectory() as fresh:
        (Path(fresh) / name).write_text(source, encoding="utf-8")
        for i, word in enumerate(words):
            if word == folder:
                words[i] = fresh
            elif word in ("-s=" + folder, "--start-directory=" + folder):
                words[i] = "--start-directory=" + fresh
        yield shlex.join(words)


def _capture(ctx: Context, command: str, files: dict[str, str], out: dict, timeout: int, newer: list[str]) -> dict:
    """One retained test must reproduce the original failure without siblings or nested packages."""
    discovery = _discovery(shlex.split(command))
    if not discovery:
        return {}
    path = ctx.project.joinpath(*discovery)
    real = path.resolve()
    if real.is_relative_to(ctx.project.resolve()) or not set(temporary_folders()).intersection(real.parents):
        return {}
    if str(path) not in files:
        raise _unrepeatable()
    with leftovers.quietly(ctx, newer), _isolated(command, files[str(path)]) as replay:
        check = run_shell(replay, ctx.project, timeout)
    count = tally.of(out)
    if not count or not count.red or not _reproduced(check) or tally.of(check) != count or _reasons(check) != _reasons(out):
        raise _unrepeatable()
    return {"discovery": str(path), "required_count": max(1, count.passed + count.failed)}


def _review_inputs(project: Path, command: str) -> set[Path]:
    """A reviewer can name a file, a runner selector or a directory containing helpers."""
    words = shlex.split(command)
    discovery = _discovery(words)
    if discovery:
        words = [discovery[0], str(Path(*discovery))]
    paths = {Path(os.path.normpath(project / word.partition("::")[0])) for word in words}
    if ("-m", "unittest") in zip(words, words[1:]):
        for word in words[words.index("unittest") + 1:]:
            parts = word.split(".")
            if all(part.isidentifier() for part in parts):
                paths.update(project.joinpath(*parts[:end]).with_suffix(".py") for end in range(1, len(parts) + 1))
    return {path for path in paths if project in path.parents}


@contextlib.contextmanager
def with_its_tests(ctx: Context, ticket: str, detail: dict, *, base: str | None = None) -> Iterator[str]:
    kept = _kept(ctx, ticket, detail["n"])
    files = read_json(kept) if kept.is_file() else {}
    command = detail["command"]
    with contextlib.ExitStack() as stack:
        if "discovery" in detail:
            source = files.pop(detail["discovery"], None)
            if source is None:
                raise _unrepeatable()
            command = stack.enter_context(_isolated(command, source))
        local = {}
        inputs = _review_inputs(ctx.project, command) if files else set()
        for name, text in files.items():
            if _metadata(name) or name in detail.get("_loose", ()):
                continue
            path = Path(name)
            if not path.is_absolute():
                # Earlier snapshots can include incidental untracked files from the checkout.
                target = ctx.project / path
                if (any(target.is_relative_to(root) for root in inputs) or fair_base.testish(name)
                        or not target.exists()):
                    local[name] = text
            else:
                with contextlib.suppress(OSError):
                    if not path.is_file() or path.read_text(encoding="utf-8", errors="replace") != text:
                        atomic_write(path, text)
        if base or local:
            paths = fair_base.plan(ctx.project, base, keep_tests=True) if base else []
            stack.enter_context(fair_base.reverted(ctx, ticket, base, paths, retained=local))
        yield command


def on_base(ctx: Context, ticket: str, detail: dict, sha: str, timeout: int) -> str:
    with with_its_tests(ctx, ticket, detail, base=sha) as replay:
        out = run_shell(replay, ctx.project, timeout, env=fair_base.base_env(ctx))
    return on_old_code(detail, out)


def check_reviewer(record: dict, session: str, tree: str | None) -> None:
    """Validate the dispatched review again under the run lock before granting credit."""
    ticket = record["ticket"]
    if record["phase"] != "integrate":
        raise FactoryError("wrong_phase", f"run '{ticket}' is in {record['phase']}; findings are filed after verify passes (integrate)")
    if session in authors(record):
        raise FactoryError("not_fresh", f"session '{session}' held the claim on '{ticket}'; a finding must come "
                           "from a fresh reviewer that did not write the patch")
    if tree is not None and (not tree or tree != (binding.latest(record) or {}).get("tree")):
        raise FactoryError("stale_review", f"the review of '{ticket}' does not match its latest pass. "
                           "Dispatch a fresh reviewer for the current version.")


@contextlib.contextmanager
def in_turn(ctx: Context) -> Iterator[None]:
    """The reviewers of a version share its checkout. Each command of theirs notes the tree, runs a test there and puts the tree back:
    two at once would put back what the other one's test was just writing."""
    with file_lock(ctx.local_state / "cache" / "findings.lock"):
        fair_base.recover(ctx)  # a killed base run left the old code in the tree
        yield


def _shown(detail: dict) -> dict:
    return {key: value for key, value in detail.items() if key not in ("why", "discovery", "required_count", "_loose")}


def add(ctx: Context, ticket: str, session: str, command: str, claim: str, timeout: int | None, *, tree: str | None = None) -> dict:
    """A fault shown on the change alone. The old code would have to take its place in the tree, where others are reading."""
    from factory_cli.verify_run import _timeout  # verify_run imports this module
    check_reviewer(runs._require(ctx, ticket), session, tree)
    override_checks.check_command(command)
    if not facts.recognised(command) and command not in profile._configured_checks(ctx):
        raise FactoryError("unrecognised_command", f"{command!r} is not a recognised runner call and not a recorded check: write what shows the "
                           "fault as a test in a file outside the project and give the runner that file, such as python3 -m pytest -q "
                           "<folder>/test_<fault>.py, with no cd, no && and no variable in front")
    limit = _timeout(ctx, timeout)
    with in_turn(ctx):
        record = runs._require(ctx, ticket)
        check_reviewer(record, session, tree)  # it may have been settled while this one waited
        newer = binding.newer(ctx.project, record)
        binding.check(ctx, record, less=newer)  # beside the reviewers' own tests the tree is what passed
        with leftovers.quietly(ctx, newer):  # and stays that: the reviewer's command writes there as any test does
            out = run_shell(command, ctx.project, limit)
        detail = {"session": session, "command": command, "claim": claim.strip(), "status": PROVEN if _reproduced(out) else "unreproduced",
                  "change": clip(out.get("output", "") or out.get("detail", "")), "why": _reasons(out)[:REASONS]}
        files = {}
        if detail["status"] == PROVEN:
            files = _tests(ctx, command, newer)
            for name in (binding.latest(record) or {}).get("loose", ()):
                files.pop(name, None)
            detail.update(_capture(ctx, command, files, out, limit, newer))
        with runs._open_record(ctx, ticket) as live:
            check_reviewer(live, session, tree)
            detail = {"n": len(recorded(live)) + 1, **detail}
            if files:
                write_json(_kept(ctx, ticket, detail["n"]), files)
            runs._event(live, "finding", detail)
            saved = runs._save(ctx, live)
    return {"ticket": ticket, "phase": saved["phase"], "finding": _shown(detail)}


def withdraw(ctx: Context, ticket: str, number: int, session: str, why: str) -> dict:
    """Another fresh reviewer takes a finding back: its fault is gone, or was none, and only its test still asks for something. The
    builder would judge their own work and the one who filed it theirs, so neither can. The report lists it, and a strike of that line
    puts it back for good."""
    record = runs.load(ctx, runs._check_ticket(ticket))
    filed = retire.filed(record, number)
    if filed is None or number in retire.overruled(record):
        raise FactoryError("not_found", f"run '{ticket}' has no open finding {number}; factory finding list {ticket} shows what it has")
    if record["phase"] not in ("build", "integrate"):
        raise FactoryError("wrong_phase", f"run '{ticket}' is in {record['phase']}; a finding is taken back while the run is in build or integrate")
    if session in authors(record) | {filed["detail"].get("session")}:
        raise FactoryError("not_fresh", f"session '{session}' wrote the change or filed the finding; another fresh reviewer takes it back")
    if not why.strip():
        raise FactoryError("invalid_text", "--why is empty: say what the test asks for and why nothing settled says so")
    retire.take_out(ctx, ticket, {"finding": number, "claim": filed["detail"]["claim"], "session": session, "text": " ".join(why.split())})
    return {"ticket": ticket, "phase": record["phase"], "finding": number, "claim": filed["detail"]["claim"], "withdrawn": " ".join(why.split())}


def evidence(ctx: Context, record: dict, base, timeout: int) -> list[dict]:
    """Verify items rerunning every blocking finding on the change, less those that a ruling (factory retire) or another reviewer took
    out. One that nobody settled before the repair is asked of the old code here."""
    items, gone = [], retire.overruled(record)
    for _index, detail in recorded(record):
        if detail["status"] not in ("blocking", PROVEN):
            continue
        name, command = f"{PREFIX}{detail['n']}", detail["command"]
        if detail["n"] in gone:
            items.append(item(name, command, "skipped", gone[detail["n"]]))
            continue
        with with_its_tests(ctx, record["ticket"], detail) as replay:
            out = run_shell(replay, ctx.project, timeout, env=fair_base.base_env(ctx))
            if "discovery" in detail and out["result"] == "pass":
                count = tally.of(out)
                if not count or count.passed < detail["required_count"]:
                    items.append(item(name, command, "fail", "Discovery did not pass as many tests as originally ran without skips."))
                    continue
        failed = out["result"] != "pass" and _reproduced(out)
        old = failed and detail["status"] == PROVEN and on_base(ctx, record["ticket"], detail, base.sha, timeout) == "pre-existing"
        result = "pass" if out["result"] == "pass" else "skipped" if old else "fail" if failed else "inconclusive"
        items.append(item(name, command, result, ("fails in the same way on the old code: " if old else "")
                          + f"{detail['claim'][:120]}: " + clip(out.get("output", "") or out.get("detail", ""))))
    return items


def refuse_open(record: dict) -> None:
    """Refuse when a finding was recorded after the latest pass verdict that blocks or that nobody has settled."""
    index, ticket = runs._last_pass(record.get("history") or []), record.get("ticket")
    blocking, proven = (", ".join(str(detail["n"]) for detail in open_ones(record, status, index)) for status in ("blocking", PROVEN))
    if blocking:
        raise FactoryError("open_finding", f"finding {blocking} reproduced after the last pass; fix it and run factory verify {ticket} again")
    if proven:
        raise FactoryError("open_finding", f"finding {proven} is proven and not settled; run factory review {ticket}")


def _add(args: argparse.Namespace, ctx: Context) -> dict:
    return add(ctx, args.ticket, args.session, args.command, args.claim, args.timeout, tree=args.tree)


def _list(args: argparse.Namespace, ctx: Context) -> dict:
    record = runs.load(ctx, runs._check_ticket(args.ticket))
    if record is None:
        raise FactoryError("not_found", f"no run record for ticket '{args.ticket}'")
    return {"ticket": args.ticket, "findings": [_shown(detail) for _index, detail in recorded(record)]}


def register(sub: argparse._SubParsersAction) -> None:
    """Add `finding add`, `finding done`, `finding withdraw` and `finding list` (pending director sign-off)."""
    from factory_cli import review  # it builds on this module
    parser = sub.add_parser("finding", help="record a reviewer finding; it blocks only if its command reproduces")
    verbs = parser.add_subparsers(dest="verb", required=True)
    add_cmd = verbs.add_parser("add", help="rerun a fresh reviewer's command and record the finding")
    add_cmd.add_argument("ticket", help="ticket id")
    add_cmd.add_argument("--session", required=True, help="the reviewer's session id; never the run's claimant")
    add_cmd.add_argument("--command", required=True, help="a command that fails on the change if the finding holds")
    add_cmd.add_argument("--claim", required=True, help="what the reviewer says is wrong, one line")
    add_cmd.add_argument("--timeout", type=int, help="seconds for the command; default checks.timeout_seconds")
    add_cmd.set_defaults(func=_add)
    done_cmd = verbs.add_parser("done", help="a fresh reviewer has read the change, whether it proved something or not")
    done_cmd.add_argument("ticket", help="ticket id")
    done_cmd.add_argument("--session", required=True, help="the reviewer's session id; never the run's claimant")
    for cmd in (add_cmd, done_cmd):
        cmd.add_argument("--tree", help="full review_tree from the verify result that dispatched this review")
    done_cmd.set_defaults(func=lambda args, ctx: review.done(ctx, args.ticket, args.session, tree=args.tree))
    back_cmd = verbs.add_parser("withdraw", help="another fresh reviewer takes a finding back whose fault is gone and whose test asks for more")
    back_cmd.add_argument("ticket", help="ticket id")
    back_cmd.add_argument("--finding", type=int, required=True, metavar="N", help="a finding of this run that blocks or is not settled, by its number")
    back_cmd.add_argument("--session", required=True, help="the reviewer's session id; neither the run's claimant nor who filed the finding")
    back_cmd.add_argument("--why", required=True, help="what the test asks for, and why nothing settled says so")
    back_cmd.set_defaults(func=lambda args, ctx: withdraw(ctx, args.ticket, args.finding, args.session, args.why))
    list_cmd = verbs.add_parser("list", help="the findings recorded on a run")
    list_cmd.add_argument("ticket", help="ticket id")
    list_cmd.set_defaults(func=_list)
