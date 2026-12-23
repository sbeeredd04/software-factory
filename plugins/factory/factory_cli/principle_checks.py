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


def _principles(ctx: Context) -> list[str]:
    active, _pending = intent.current(intent.read_entries(ctx))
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


def _unshown(tree: Path, base: str, renamed: str) -> Iterator[list[str]]:
    """The text files git only says differ, because an attribute calls them `-diff` or `binary`: their names, some at a time."""
    names: list[str] = []
    fields = iter(_git(tree, *_DIFF, "--numstat", "-z", renamed, base, "--").split(b"\0"))
    for field in fields:
        added, _, rest = field.partition(b"\t")
        name = rest.partition(b"\t")[2]
        both = [name] if name or not rest else [next(fields), next(fields)]  # a renamed file names its old path first
        if added == b"-" and _is_text(tree / both[-1].decode("utf-8", "surrogateescape")):
            names += [one.decode("utf-8", "surrogateescape") for one in both]
        if len(names) >= NAMES:
            yield names
            names = []
    if names:
        yield names


def _changed(tree: Path, base: str, renames: bool) -> Iterator[tuple[str, int, str]]:
    renamed = "-M" if renames else "--no-renames"
    yield from _added(_git(tree, *_DIFF, "-U0", renamed, base, "--"))
    for names in _unshown(tree, base, renamed):
        yield from _added(_git(tree, *_DIFF, "-U0", "--text", renamed, base, "--", *names))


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
    pattern, scope = re.compile(check["grep"]), check.get("scope") or ["*"]
    return [f"{rel}:{number}" for rel, number, text in added_lines(tree, base)
            if any(fnmatch.fnmatch(rel, glob) for glob in scope) and pattern.search(text)]


def _gate(ctx: Context, command: str) -> None:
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
    if principle not in _principles(ctx):
        raise FactoryError("unknown_principle", f"'{principle}' is not an active principle in the intent record")
    if "grep" in check:
        try:
            re.compile(check["grep"])
        except re.error as exc:
            raise FactoryError("invalid_grep", f"--grep does not compile: {exc}") from exc
    else:
        _gate(ctx, check["command"])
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
    profile._ignore_profile(ctx)
    saved.parent.mkdir(parents=True, exist_ok=True)
    saved.write_text(patch, encoding="utf-8")
    entry = {**check, "proven": proven, "untouched": untouched, "broken": broken,
             "break": saved.relative_to(ctx.state).as_posix(), "proven_at": now()}
    doc = load(ctx)
    doc["checks"][principle] = entry
    write_json(_path(ctx), doc)
    return {"principle": principle, **entry}


def show(ctx: Context) -> dict:
    checks, ids = load(ctx)["checks"], _principles(ctx)
    return {"enforced": [{"principle": p, **checks[p]} for p in ids if checks.get(p, {}).get("proven")],
            "unproven": [p for p in ids if p in checks and not checks[p].get("proven")],
            "advisory": [p for p in ids if not checks.get(p, {}).get("proven")]}


def evidence(ctx: Context, base, timeout: int) -> tuple[list[dict], list[str]]:
    """Verify items for the proven checks on the change, and the advisory principle ids."""
    state = show(ctx)
    items = []
    for check in state["enforced"]:
        name = f"{PREFIX}{check['principle']}"
        if "grep" in check:
            hits = grep(ctx.project, base.sha, check)
            items.append(item(name, f"grep {check['grep']}", "fail" if hits else "pass",
                              ("violates at " + ", ".join(hits[:20])) if hits else "no added line matches"))
            continue
        head = run_shell(check["command"], ctx.project, timeout)
        if head["result"] != "fail" or head.get("code") in (126, 127):
            result = "pass" if head["result"] == "pass" else "inconclusive"
            items.append(item(name, check["command"], result, clip(head.get("output", "") or head.get("detail", ""))))
            continue
        on_base = base.run(check["command"], timeout)
        result = "fail" if on_base["result"] == "pass" else "inconclusive"
        items.append(item(name, check["command"], result,
                          ("fails on the change and passes on the base: " if result == "fail" else
                           "fails on the base too: ") + clip(head.get("output", ""))))
    return items, state["advisory"]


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
