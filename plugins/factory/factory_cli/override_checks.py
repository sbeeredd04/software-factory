"""`factory config set-checks`: rewrite only the [checks] table of .factory/overrides.toml.

The table holds test, lint and types. types is written only when it is set or was
already in the file, so a project that never configured it keeps its file unchanged.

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

from factory_cli.common import Context, FactoryError, atomic_write
from factory_cli.settings import broad_rules

KEYS = ("test", "lint", "types")
_LINE = re.compile(r"[^\n]*\n|[^\n]+")
_HEADER = re.compile(r"[ \t]*\[[ \t]*([A-Za-z0-9_.-]+)[ \t]*\][ \t]*(?:#.*)?")
_ARRAY_HEADER = re.compile(r"[ \t]*\[\[.*\]\][ \t]*(?:#.*)?")
_CONTROL = re.compile(r"[\x00-\x1f\x7f]")


def check_command(command: str) -> str:
    """Refuse a command that is empty, a wildcard, or would allow every Bash command."""
    if _CONTROL.search(command):
        raise FactoryError("unsafe_permission", f"check command {command!r} holds a control character; give one line")
    if not command.strip() or command.strip() == "*" or broad_rules([f"Bash({command})"]):
        raise FactoryError("unsafe_permission", f"check command {command!r} is too broad; name the exact command, "
                           "for example \"python3 -m pytest -q\"")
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


def _block(want: dict[str, list[str]], newline: str) -> list[str]:
    def array(values: list[str]) -> str:
        return "[" + ", ".join(json.dumps(value, ensure_ascii=False) for value in values) + "]"
    return [f"{key} = {array(want[key])}{newline}" for key in KEYS if key in want]


def splice(text: str, want: dict[str, list[str]]) -> str:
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
        return prefix + f"[checks]{newline}" + "".join(_block(want, newline))
    end = next((i for i in range(start + 1, len(lines)) if _header_name(lines[i]) is not None), len(lines))
    while end > start + 1 and (not lines[end - 1].strip() or lines[end - 1].lstrip().startswith("#")):
        end -= 1
    header = lines[start] if lines[start].endswith("\n") else lines[start] + newline
    return "".join([*lines[:start], header, *_block(want, newline), *lines[end:]])


def _current(doc: dict, key: str, path: Path) -> list[str]:
    checks = doc.get("checks", {})
    value = checks.get(key, []) if isinstance(checks, dict) else []
    if not isinstance(value, list) or not all(isinstance(item, str) for item in value):
        raise FactoryError("corrupt_config", f"{path} checks.{key} must be a list of command strings")
    return value


def _confirm(old: dict, new: dict, want: dict[str, list[str]], path: Path) -> None:
    """The splice changed the [checks] keys in want and nothing else."""
    others_kept = {k: v for k, v in old.items() if k != "checks"} == {k: v for k, v in new.items() if k != "checks"}
    checks = new.get("checks")
    if not others_kept or not isinstance(checks, dict) or any(checks.get(k) != v for k, v in want.items()):
        raise FactoryError("unsupported_override", f"{path} sets checks in a form set-checks cannot rewrite safely "
                           "(for example dotted checks.* keys or an inline table); run factory doctor and ask the developer how to restructure [checks]")


def set_checks(ctx: Context, path: Path, test: list[str] | None, lint: list[str] | None,
               types: list[str] | None = None) -> dict:
    """Set checks.test, checks.lint and checks.types; a key not given keeps its current value."""
    raw = path.read_bytes() if path.is_file() else b""
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError as exc:
        raise FactoryError("corrupt_config", f"{path} is not valid UTF-8: {exc}") from exc
    old = _parse(text, path)
    given = {"test": test, "lint": lint, "types": types}
    want = {
        key: [check_command(c) for c in given[key]] if given[key] is not None else _current(old, key, path)
        for key in KEYS
    }
    old_checks = old.get("checks") if isinstance(old.get("checks"), dict) else {}
    if not want["types"] and "types" not in old_checks:
        del want["types"]
    new_text = splice(text, want)
    try:
        new = tomllib.loads(new_text)
    except tomllib.TOMLDecodeError:
        new = {}
    _confirm(old, new, want, path)
    changed = new_text != text
    if changed:
        mode = path.stat().st_mode & 0o777 if path.is_file() else 0o644
        atomic_write(path, new_text)
        os.chmod(path, mode)
    return {"path": str(path.relative_to(ctx.project)), "checks": want, "changed": changed}
