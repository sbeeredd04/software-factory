"""Context size measurement for the R6 baseline (ARCHITECTURE.md AD-12).

start_bytes: every skill's frontmatter description (and when_to_use) plus the
measured status line (status_bytes: the project's line and its newline). full_bytes: start_bytes plus every SKILL.md body, every
file under skills/*/references, and every file under the plugin references/.
"""

from __future__ import annotations

import argparse
from pathlib import Path

from factory_cli import project
from factory_cli.common import Context, FactoryError

START_KEYS = ("description", "when_to_use")
FENCE = "---"
BLOCK_INDICATORS = frozenset({">", ">-", ">+", "|", "|-", "|+"})


def register(sub: argparse._SubParsersAction) -> None:
    parser = sub.add_parser("context-size", help="measure skill context bytes (R6)")
    parser.add_argument("--plugin-root", help="plugin directory (default: this plugin)")
    parser.set_defaults(func=handle_context_size)


def handle_context_size(args: argparse.Namespace, ctx: Context) -> dict:
    root = Path(args.plugin_root).resolve() if args.plugin_root else ctx.plugin_root
    return measure(root, status_bytes(ctx))


def status_bytes(ctx: Context | None = None) -> int:
    """Bytes of the SessionStart status line plus its newline; the not-set-up line without a project."""
    line = project.NOT_SET_UP
    if ctx is not None:
        line = project.status(ctx)["line"]
    return _utf8_len(line) + 1


def measure(root: Path, status: int | None = None) -> dict:
    """Byte counts for one plugin directory; status defaults to the not-set-up line."""
    if not root.is_dir():
        raise FactoryError("not_found", f"plugin root {root} is not a directory")
    status = status_bytes() if status is None else status
    skills = [_measure_skill(path) for path in sorted(root.glob("skills/*/SKILL.md"))]
    plugin_refs = _tree_bytes(root / "references")
    start = status + sum(s["description_bytes"] for s in skills)
    loaded = sum(s["body_bytes"] + s["reference_bytes"] for s in skills)
    return {
        "start_bytes": start,
        "status_bytes": status,
        "full_bytes": start + loaded + plugin_refs,
        "skills": skills,
    }


def _measure_skill(skill_md: Path) -> dict:
    try:
        fields, body = parse_frontmatter(skill_md.read_text(encoding="utf-8"))
    except (OSError, ValueError) as exc:
        raise FactoryError("corrupt_frontmatter", f"{skill_md}: {exc}") from exc
    described = sum(_utf8_len(fields.get(key, "")) for key in START_KEYS)
    return {
        "name": fields.get("name") or skill_md.parent.name,
        "description_bytes": described,
        "body_bytes": _utf8_len(body),
        "reference_bytes": _tree_bytes(skill_md.parent / "references"),
    }


def _utf8_len(text: str) -> int:
    return len(text.encode("utf-8"))


def _tree_bytes(directory: Path) -> int:
    """Total size of every regular file under a directory; 0 when absent."""
    if not directory.is_dir():
        return 0
    return sum(path.stat().st_size for path in directory.rglob("*") if path.is_file())


def parse_frontmatter(text: str) -> tuple[dict[str, str], str]:
    """Split leading '---' frontmatter into (fields, body).

    Supports `key: value`, quoted values, and block scalars (`>`, `>-`, `|`, `|-`)
    with indented continuation lines. Text without frontmatter is all body.
    Raises ValueError when the opening fence has no closing fence.
    """
    lines = text.splitlines(keepends=True)
    if not lines or lines[0].strip() != FENCE:
        return {}, text
    for index in range(1, len(lines)):
        if lines[index].strip() == FENCE:
            header = [line.rstrip("\r\n") for line in lines[1:index]]
            return _parse_fields(header), "".join(lines[index + 1:])
    raise ValueError("frontmatter has no closing '---' line")


def _is_continuation(line: str) -> bool:
    return not line.strip() or line[:1] in (" ", "\t")


def _parse_fields(lines: list[str]) -> dict[str, str]:
    fields: dict[str, str] = {}
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if _is_continuation(line) or line.startswith("#"):
            continue
        key, sep, raw = line.partition(":")
        if not sep:
            continue
        continuation: list[str] = []
        while index < len(lines) and _is_continuation(lines[index]):
            continuation.append(lines[index])
            index += 1
        fields[key.strip()] = _scalar(raw.strip(), continuation)
    return fields


def _scalar(raw: str, continuation: list[str]) -> str:
    """Resolve one value from its first-line text and indented continuation lines."""
    parts = [line.strip() for line in continuation]
    while parts and not parts[-1]:
        parts.pop()
    if raw in BLOCK_INDICATORS:
        return "\n".join(parts) if raw.startswith("|") else _fold(parts)
    value = _fold([raw, *parts] if raw else parts)
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ("'", '"'):
        return _unquote(value)
    return value


def _fold(parts: list[str]) -> str:
    """Folded style: lines join with spaces, blank lines become newlines."""
    out = ""
    for part in parts:
        if not part:
            out += "\n"
        elif out and not out.endswith("\n"):
            out += f" {part}"
        else:
            out += part
    return out


def _unquote(raw: str) -> str:
    inner = raw[1:-1]
    if raw[0] == "'":
        return inner.replace("''", "'")
    return inner.replace('\\"', '"').replace("\\\\", "\\")
