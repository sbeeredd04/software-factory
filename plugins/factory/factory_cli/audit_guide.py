"""`factory audit guide`: the judging rules for one audit kind, served from the skill's references.

The skill's reference files live in the plugin folder, outside the project, where a session
with only `Bash(factory *)` and project file tools cannot read them. The kernel prints the
parts a kind needs: the kind's facts and candidates (kinds.md), the general judging and
reading rules and the kind's own rules (read.md, for judge and hybrid kinds), and the draft
shape (schema.md). `guide apply` prints apply.md.
"""

from __future__ import annotations

import re
from pathlib import Path

from factory_cli.common import Context, FactoryError

REFERENCES = Path("skills") / "audit" / "references"
READ_SECTION = {"instructions": "docs and instructions", "docs": "docs and instructions", "comments": "comments",
                "deadcode": "deadcode"}


def _sections(text: str) -> tuple[str, dict[str, str]]:
    """The text before the first `## ` heading, and each `## ` section by its heading."""
    parts = re.split(r"(?m)^## ", text)
    sections = {}
    for part in parts[1:]:
        heading = part.partition("\n")[0]
        sections[heading.strip()] = f"## {part.rstrip()}\n"
    return parts[0].rstrip() + "\n", sections


def _read(ctx: Context, name: str) -> str:
    path = ctx.plugin_root / REFERENCES / name
    try:
        return path.read_text(encoding="utf-8")
    except OSError as exc:
        raise FactoryError("missing_reference", f"the audit reference {name} is not in the plugin: {exc}") from exc


def guide(ctx: Context, kind: str, kinds: tuple[str, ...], mode: str | None) -> dict:
    """The rules for kind (or apply.md for `apply`), as Markdown text."""
    if kind == "apply":
        return {"kind": "apply", "guide": _read(ctx, "apply.md")}
    if kind not in kinds:
        raise FactoryError("invalid_kind", f"audit guide takes one of {', '.join(kinds)} or apply; got {kind!r}")
    intro, by_kind = _sections(_read(ctx, "kinds.md"))
    parts = [intro, by_kind.get(kind, "")]
    if kind in READ_SECTION:
        head, by_heading = _sections(_read(ctx, "read.md"))
        general = [body for heading, body in by_heading.items() if heading not in READ_SECTION.values()]
        parts += [head, *general, by_heading.get(READ_SECTION[kind], "")]
    parts.append(_read(ctx, "schema.md"))
    return {"kind": kind, "mode": mode, "guide": "\n".join(p for p in parts if p.strip())}
