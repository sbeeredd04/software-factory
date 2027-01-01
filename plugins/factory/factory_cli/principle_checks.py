"""Principles to checks: a principle is enforced only by a check proven on a planted break.

Pending director sign-off. `factory principle prove ID --break PATCH` records one check for an
active principle of the intent record: a regex over the lines a change adds (`--grep`, with
optional `--scope` globs) or a command (`--command`, a recognised runner call or a recorded
check). It is proven only when, in a scratch worktree of HEAD, it passes untouched and fails with
the break patch applied. An unproven check is recorded too and is never run by verify.

`factory verify` runs the proven checks on the change. A regex match on an added line fails
with file:line. A failing command fails when it passes on the fair base, and is inconclusive when
the base fails too. Active principles without a proven check are reported as advisory.
"""

from __future__ import annotations

import argparse
import ast
import fnmatch
import os
import re
import subprocess
from collections.abc import Iterator
from pathlib import Path

from factory_cli import facts, intent, override_checks, planted, profile
from factory_cli.common import Context, FactoryError, now, read_json, write_json
from factory_cli.verify_shell import clip, item, run_shell

CHECKS = "profile/principle-checks.json"
BREAKS = "profile/breaks"
PREFIX = "principle "
# What git prints must not depend on the user's settings: no color, converter, driver or prefix of their own. -U0 stands
# only where the lines are wanted, since it prints them after the records of --numstat too. --relative names a file from
# the project, as a scope and the untracked files do, when the project is a folder of the repository.
_DIFF = ("--literal-pathspecs", "-c", "core.quotePath=true", "diff", "--relative", "--no-color", "--no-ext-diff",
         "--no-textconv", "--src-prefix=a/", "--dst-prefix=b/")
NAMES = 500  # paths on one git command line: a vendored folder can hold more than the system allows
_HUNK = re.compile(rb"@@ -\d+(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")


def _path(ctx: Context) -> Path:
    return ctx.state / CHECKS


def load(ctx: Context) -> dict:
    doc = read_json(_path(ctx)) if _path(ctx).is_file() else None
    return doc if isinstance(doc, dict) and isinstance(doc.get("checks"), dict) else {"schema": 1, "checks": {}}


def _principles(entries: list[dict]) -> list[str]:
    active, _pending = intent.current(entries)
    return [entry["id"] for entry in active if entry.get("type") == "principle"]


def _git(tree: Path, *args: str) -> bytes:
    return subprocess.run(["git", "-C", str(tree), *args], capture_output=True, check=True).stdout


def _text(raw: bytes) -> str:
    return raw.removesuffix(b"\r").decode("utf-8", "replace")


def _new_path(header: bytes) -> str:
    """The path a `+++ ` line names, "" when the file is gone. Git ends a name that holds a space with a tab and
    quotes an odd one as C does, which is how Python writes bytes."""
    name = header[4:].removesuffix(b"\t")
    if name.startswith(b'"'):
        name = ast.literal_eval("b" + name.decode("ascii"))
    return name[2:].decode("utf-8", "surrogateescape") if name.startswith(b"b/") else ""


def _is_text(path: Path) -> bool:
    """Git's own test for a text file: no NUL in its first 8000 bytes. A link, a folder or a file that is gone holds none."""
    try:
        with path.open("rb") as body:
            return not path.is_symlink() and b"\0" not in body.read(8000)
    except OSError:
        return False


def _staged_text(tree: Path, rel: str) -> bool:
    """Read only the prefix of a possibly large binary, from the index rather than a filtered checkout."""
    with subprocess.Popen(["git", "-C", str(tree), "cat-file", "blob", f":./{rel}"], stdout=subprocess.PIPE) as proc:
        prefix = proc.stdout.read(8000)
    if len(prefix) < 8000 and proc.returncode:
        raise FactoryError("git_failed", f"cannot read the staged content of {rel}")
    return b"\0" not in prefix


def _unshown(tree: Path, base: str, renamed: str, staged: bool) -> Iterator[list[str]]:
    """The text files git only says differ, because an attribute calls them `-diff` or `binary`: their names, some at a time."""
    names: list[str] = []
    options = ("--cached", "--diff-filter=d") if staged else ()
    fields = iter(_git(tree, *_DIFF, "--numstat", "-z", *options, renamed, base, "--").split(b"\0"))
    for field in fields:
        added, _, rest = field.partition(b"\t")
        name = rest.partition(b"\t")[2]
        both = [name] if name or not rest else [next(fields), next(fields)]  # a renamed file names its old path first
        if added != b"-":
            continue
        rel = both[-1].decode("utf-8", "surrogateescape")
        if staged:
            if rel.startswith(".factory/") or not _staged_text(tree, rel):
                continue
        elif not _is_text(tree / rel):
            continue
        names += [one.decode("utf-8", "surrogateescape") for one in both]
        if len(names) >= NAMES:
            yield names
            names = []
    if names:
        yield names


def _changed(tree: Path, base: str, renames: bool, *, staged: bool = False) -> Iterator[tuple[str, int, str]]:
    renamed = "-M" if renames else "--no-renames"
    diff = (*_DIFF, "-U0", "--cached") if staged else (*_DIFF, "-U0")
    yield from _added(_git(tree, *diff, renamed, base, "--"))
    for names in _unshown(tree, base, renamed, staged):
        yield from _added(_git(tree, *diff, "--text", renamed, base, "--", *names))


def _added(diff: bytes) -> Iterator[tuple[str, int, str]]:
    path, line, old, new = "", 0, 0, 0
    for raw in diff.split(b"\n"):
        if old > 0 or new > 0:  # inside a hunk every line is content, whatever it looks like
            if raw.startswith(b"+"):
                yield path, line, _text(raw[1:])
            if not raw.startswith((b"-", b"\\")):
                line, new = line + 1, new - 1
            if not raw.startswith((b"+", b"\\")):
                old -= 1
        elif (match := _HUNK.match(raw)):
            old, line, new = int(match[1] or 1), int(match[2]), int(match[3] or 1)
        elif raw.startswith(b"+++ "):
            path = _new_path(raw)


def _untracked(tree: Path) -> Iterator[tuple[str, int, str]]:
    for name in _git(tree, "ls-files", "--others", "--exclude-standard", "-z").split(b"\0"):
        path = tree / (rel := name.decode("utf-8", "surrogateescape"))
        if name and _is_text(path) and (body := path.read_bytes()):
            for number, raw in enumerate(body.removesuffix(b"\n").split(b"\n"), 1):
                yield rel, number, _text(raw)


def added_lines(tree: Path, base: str, renames: bool = False) -> list[tuple[str, int, str]]:
    """(path, line, text) for each line the working tree adds over base. An untracked file counts whole, and so does
    a renamed one unless renames is set."""
    return [entry for entry in (*_changed(tree, base, renames), *_untracked(tree)) if not entry[0].startswith(".factory/")]


def grep(tree: Path, base: str, check: dict) -> list[str]:
    """file:line for each added line in scope that the check's regex matches."""
    return _matches(added_lines(tree, base), check)


def _matches(lines: list[tuple[str, int, str]], check: dict) -> list[str]:
    pattern, scope = re.compile(check["grep"]), check.get("scope") or ["*"]
    return [f"{rel}:{number}" for rel, number, text in lines
            if any(fnmatch.fnmatch(rel, glob) for glob in scope) and pattern.search(text)]


def _grep_item(name: str, check: dict, hits: list[str]) -> dict:
    return item(name, f"grep {check['grep']}", "fail" if hits else "pass",
                ("violates at " + ", ".join(hits[:20])) if hits else "no added line matches")


def landing_evidence(tree: Path, tip: str, rules: dict) -> list[dict]:
    """A merge can bring in a verified prerequisite outside the child's own diff."""
    checks = [(pid, rule) for pid, rule in rules.items() if "grep" in rule]
    if not checks:
        return []
    try:
        lines = [row for row in _changed(tree, tip, False, staged=True) if not row[0].startswith(".factory/")]
    except subprocess.CalledProcessError as exc:
        raise FactoryError("git_failed", "cannot check staged additions against the integration tip") from exc
    return [_grep_item(f"{PREFIX}{pid}", rule, _matches(lines, rule)) for pid, rule in checks]


def require_command(ctx: Context, command: str) -> None:
    override_checks.check_command(command)
    if not facts.recognised(command) and command not in profile._configured_checks(ctx):
        raise FactoryError("unrecognised_command", f"{command!r} is not a recognised runner call and not a recorded "
                           "check; record it with factory config set-checks first")


def _run(tree: Path, check: dict, timeout: int) -> dict:
    """{result: pass|fail|error, detail} for one check on the tree against its HEAD."""
    if "grep" in check:
        hits = grep(tree, "HEAD", check)
        return {"result": "fail" if hits else "pass", "detail": ", ".join(hits[:10])}
    # no bytecode: a same-size edit in the same second would otherwise run the cached module
    out = run_shell(check["command"], tree, timeout, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"})
    result = out["result"] if out.get("code") not in (126, 127) else "error"
    return {"result": result, "detail": clip(out.get("output", "") or out.get("detail", ""))}


def prove(ctx: Context, principle: str, check: dict, patch_file: Path, timeout: int | None) -> dict:
    if principle not in _principles(intent.read_entries(ctx)):
        raise FactoryError("unknown_principle", f"'{principle}' is not an active principle in the intent record")
    if "grep" in check:
        try:
            re.compile(check["grep"])
        except re.error as exc:
            raise FactoryError("invalid_grep", f"--grep does not compile: {exc}") from exc
    else:
        require_command(ctx, check["command"])
    try:
        patch = patch_file.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        raise FactoryError("invalid_break", f"cannot read the break patch {patch_file}: {exc}") from exc
    limit = profile._timeout(ctx, timeout)
    with profile.Scratch(ctx.project) as tree:
        untouched = _run(tree, check, limit)
        touched = planted._touched(tree, patch)
        problem = touched if isinstance(touched, str) else planted._apply(tree, patch)
        broken = {"result": "error", "detail": f"break patch does not apply: {problem}"} if problem else _run(tree, check, limit)
        if not problem:
            planted._apply(tree, patch, reverse=True)
    proven = untouched["result"] == "pass" and broken["result"] == "fail"
    saved = ctx.state / BREAKS / f"{principle}.patch"
    with intent.rule_lock(ctx):
        if principle not in _principles(intent.read_entries(ctx)):
            raise FactoryError("unknown_principle", f"'{principle}' was superseded during the proof")
        profile._ignore_profile(ctx)
        saved.parent.mkdir(parents=True, exist_ok=True)
        saved.write_text(patch, encoding="utf-8")
        entry = {**check, "proven": proven, "untouched": untouched, "broken": broken,
                 "break": saved.relative_to(ctx.state).as_posix(), "proven_at": now()}
        doc = load(ctx)
        doc["checks"][principle] = entry
        write_json(_path(ctx), doc)
    return {"principle": principle, **entry}


def _coverage_gaps(entries: list[dict], checks: dict, advisory: list[str]) -> list[dict]:
    """Track the last proven rule through rewordings until a replacement is proven or retired."""
    prior: dict[str, list[str]] = {}
    for entry in entries:
        if entry.get("status") == "pending":
            continue  # The check stays with the active rule until a decision replaces it.
        # A stale reference to an already retired id cannot retire its check again.
        inherited = [p for old in entry.get("supersedes") or [] for p in prior.pop(old, [])]
        if entry.get("type") == "principle":
            pid = entry["id"]
            prior[pid] = [pid] if checks.get(pid, {}).get("proven") else inherited
    return [{"principle": pid, "previous": prior[pid],
             "action": f"Prove a check for the new rule with factory principle prove {pid} "
                       '--command "<check>" --break "<patch>", then confirm it in factory principle show.'}
            for pid in advisory if prior.get(pid)]


def show(ctx: Context) -> dict:
    entries = intent.read_entries(ctx)
    checks, ids = load(ctx)["checks"], _principles(entries)
    advisory = [p for p in ids if not checks.get(p, {}).get("proven")]
    return {"enforced": [{"principle": p, **checks[p]} for p in ids if checks.get(p, {}).get("proven")],
            "unproven": [p for p in advisory if p in checks],
            "advisory": advisory, "coverage_gaps": _coverage_gaps(entries, checks, advisory)}


def definitions(enforced: list[dict]) -> dict:
    """The inputs that decide a check, independent of its proof, order and repeated globs."""
    return {
        check["principle"]: ({"grep": check["grep"], "scope": sorted(set(check.get("scope") or ["*"]))}
                             if "grep" in check else {"command": check["command"]})
        for check in enforced
    }


def command_item(tree: Path, name: str, command: str, base, timeout: int, *, keep_tests: bool = True) -> dict:
    """Compare a worker or proposed merge with its own fair base only when the command fails."""
    head = run_shell(command, tree, timeout)
    detail = clip(head.get("output") or head.get("detail", ""))
    if head["result"] != "fail" or head.get("code") in (126, 127):
        return item(name, command, "pass" if head["result"] == "pass" else "inconclusive", detail)
    prior = base.run(command, timeout, keep_tests=keep_tests)
    if prior["result"] == "pass":
        return item(name, command, "fail", "fails on the change and passes on the base: " + detail)
    if prior["result"] == "error" or prior.get("code") in (126, 127):
        return item(name, command, "inconclusive", "cannot compare on the base: " + clip(prior["detail"]))
    return item(name, command, "inconclusive", "fails on the base too: " + detail)


def evidence(ctx: Context, base, timeout: int) -> tuple[list[dict], dict, dict]:
    """Return gating evidence and the advisory report from the same check snapshot."""
    state = show(ctx)
    items = []
    lines = None
    for check in state["enforced"]:
        name = f"{PREFIX}{check['principle']}"
        if "grep" in check:
            if lines is None:
                lines = added_lines(ctx.project, base.sha)
            items.append(_grep_item(name, check, _matches(lines, check)))
            continue
        lines = None  # A command can change the files the next grep must inspect.
        items.append(command_item(ctx.project, name, check["command"], base, timeout))
    report = {"advisory": state["advisory"], "coverage_gaps": state["coverage_gaps"]}
    return items, report, definitions(state["enforced"])


def _prove(args: argparse.Namespace, ctx: Context) -> dict:
    if bool(args.grep) == bool(args.command):
        raise FactoryError("invalid_check", "give exactly one of --grep REGEX or --command CMD")
    check = {"grep": args.grep, "scope": args.scope or []} if args.grep else {"command": args.command}
    return prove(ctx, args.principle, check, Path(args.break_patch), args.timeout)


def register(sub: argparse._SubParsersAction) -> None:
    """Add `principle prove` and `principle show` (pending director sign-off)."""
    parser = sub.add_parser("principle", help="enforce principles with checks proven on a planted break")
    verbs = parser.add_subparsers(dest="verb", required=True)
    prove_cmd = verbs.add_parser("prove", help="prove one principle's check on a break patch and record it")
    prove_cmd.add_argument("principle", help="an active principle id, e.g. I3")
    prove_cmd.add_argument("--grep", help="a regex no added line may match")
    prove_cmd.add_argument("--scope", action="append", metavar="GLOB", help="limit --grep to these paths; repeat")
    prove_cmd.add_argument("--command", help="a command that must pass (a runner call or a recorded check)")
    prove_cmd.add_argument("--break", dest="break_patch", required=True, metavar="PATCH",
                           help="a patch that violates the principle; the check must fail with it applied")
    prove_cmd.add_argument("--timeout", type=int, help="seconds for the command")
    prove_cmd.set_defaults(func=_prove)
    verbs.add_parser("show", help="enforced, unproven and advisory principles").set_defaults(func=lambda a, c: show(c))
