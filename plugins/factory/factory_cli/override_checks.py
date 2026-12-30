"""`factory config set-checks`: rewrite only the [checks] table of .factory/overrides.toml.

The stdlib has no TOML writer, so this is a text splice: the [checks] block (its header
line through its last key line) is replaced, and every other byte of the file stays as
it was, comments and other tables included. The result is parsed again before it is
written; anything that would change another table, or fail to parse, is refused.
"""

from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path

from factory_cli.common import Context, FactoryError, atomic_write, shown
from factory_cli.settings import broad_rules
from factory_cli.shell import tokenize

KEYS = ("test", "lint")
_LINE = re.compile(r"[^\n]*\n|[^\n]+")
_HEADER = re.compile(r"[ \t]*\[[ \t]*([A-Za-z0-9_.-]+)[ \t]*\][ \t]*(?:#.*)?")
_ARRAY_HEADER = re.compile(r"[ \t]*\[\[.*\]\][ \t]*(?:#.*)?")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")
_MARKS = re.compile(r">\||[<>]&|&>|&&|\|\||[;|&]")  # a redirect such as 2>&1 or >| is none of the marks that end a command


def check_command(command: str) -> str:
    """Refuse a command that is empty, a wildcard, or would allow every Bash command."""
    if _CONTROL.search(command):
        raise FactoryError("unsafe_permission", f"check command {command!r} holds a control character; give one line")
    if not command.strip() or command.strip() == "*" or broad_rules([f"Bash({command})"]):
        raise FactoryError("unsafe_permission", f"check command {command!r} is too broad; name the exact command, "
                           "for example \"python3 -m pytest -q\"")
    return command


def own_exit(command: str) -> str:
    """Refuse a test or lint command whose exit code is not its runner's: behind a pipe, || or ; it can end green on a red
    run, and then it passes every ticket. && stays: what stands before it must succeed. Quoted text is not read."""
    marks = [mark for token in tokenize(command) if set(token) <= set("();<>|&") for mark in _MARKS.findall(token)]
    masks = sorted({mark for mark in marks if mark in ("|", "||", ";", "&")})
    if masks:
        raise FactoryError("masked_exit", f"check command {command!r} does not end with the exit code of its runner: behind "
                           f"{' and '.join(masks)} a red run can end green. Record the command without that, for example "
                           "\"python3 -m pytest -q\", and a second command as a second --test or --lint")
    return command


def _parse(text: str, path: Path) -> dict:
    try:
        return tomllib.loads(text)
    except tomllib.TOMLDecodeError as exc:
        raise FactoryError("corrupt_config", f"{path} is not valid TOML: {exc}") from exc


def _header_name(line: str) -> str | None:
    """The table name of a header line; "[[...]]" array headers give an empty name."""
    bare = line.rstrip("\r\n")
    if _ARRAY_HEADER.fullmatch(bare):
        return ""
    match = _HEADER.fullmatch(bare)
    return match.group(1) if match else None


def _block(checks: dict, newline: str) -> list[str]:
    """The commands first, then what else the table sets, such as timeout_seconds. JSON writes these values as TOML does."""
    keys = [*KEYS, *(key for key in checks if key not in KEYS)]
    return [f"{key} = {json.dumps(checks[key], ensure_ascii=False)}{newline}" for key in keys]


def splice(text: str, checks: dict) -> str:
    """The file text with its [checks] block replaced, or a [checks] block appended."""
    newline = "\r\n" if "\r\n" in text else "\n"
    lines = _LINE.findall(text)
    start = next((i for i, line in enumerate(lines) if _header_name(line) == "checks"), None)
    if start is None:
        prefix = text
        if prefix and not prefix.endswith("\n"):
            prefix += newline
        if prefix.strip() and not prefix.endswith(newline * 2):
            prefix += newline
        return prefix + f"[checks]{newline}" + "".join(_block(checks, newline))
    end = next((i for i in range(start + 1, len(lines)) if _header_name(lines[i]) is not None), len(lines))
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
        end -= 1
    header = lines[start] if lines[start].endswith("\n") else lines[start] + newline
    return "".join([*lines[:start], header, *_block(checks, newline), *lines[end:]])


def wrote(before: str, now: str) -> bool:
    """Whether set-checks makes now out of before, to the letter: a comment, a key or a table of a person's is none of its."""
    held, checks = (tomllib.loads(text).get("checks") or {} for text in (before, now))
    return now == before or splice(before, {**held, **{key: checks[key] for key in KEYS if key in checks}}) == now


def _current(doc: dict, key: str, path: Path) -> list[str]:
    checks = doc.get("checks", {})
    value = checks.get(key, []) if isinstance(checks, dict) else []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise FactoryError("corrupt_config", f"{path} checks.{key} must be a list of command strings")
    return value


def _confirm(old: dict, new: dict, checks: dict, path: Path) -> None:
    """The splice changed checks.test and checks.lint and nothing else."""
    others_kept = {k: v for k, v in old.items() if k != "checks"} == {k: v for k, v in new.items() if k != "checks"}
    if not others_kept or new.get("checks") != checks:
        raise FactoryError("unsupported_override", f"{path} sets checks in a form set-checks cannot rewrite safely "
                           "(for example dotted checks.* keys or an inline table); run factory doctor and ask the director how to restructure [checks]")


def set_checks(ctx: Context, path: Path, test: list[str] | None, lint: list[str] | None, new: str = "") -> dict:
    """Set checks.test and checks.lint; a key not given keeps its current value. A file that is not there yet starts with new."""
    raw = path.read_bytes() if path.is_file() else new.encode("utf-8")
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FactoryError("corrupt_config", f"{path} is not valid UTF-8: {exc}") from exc
    old = _parse(text, path)
    want = {
        "test": [own_exit(check_command(c)) for c in test] if test is not None else _current(old, "test", path),
        "lint": [own_exit(check_command(c)) for c in lint] if lint is not None else _current(old, "lint", path),
    }
    set_already = old.get("checks")
    checks = {**(set_already if isinstance(set_already, dict) else {}), **want}
    new_text = splice(text, checks)
    try:
        new = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError:
        new = {}
    _confirm(old, new, checks, path)
    changed = new_text != text
    if changed:
        mode = path.stat().st_mode & 0o777 if path.is_file() else 0o644
        atomic_write(path, new_text)
        os.chmod(path, mode)
    return {"path": shown(ctx, path), "checks": want, "changed": changed}
