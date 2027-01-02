#!/usr/bin/env python3
"""Lint Claude Code skills against docs/SKILL-STANDARD.md (docs/ARCHITECTURE.md AD-13).

Usage: python3 scripts/skill_lint.py <plugin-or-skill dir> [...]

A directory holding SKILL.md is one skill. A directory holding skills/ is a plugin, and
every skills/<name>/SKILL.md in it is linted. Prints one JSON object on stdout:
{"ok": bool, "problems": [{"skill", "code", "level", "message"}]}. Exit 1 when any
problem has level "error"; warnings are reported but do not fail. Exit 2 on bad usage.
"""

from __future__ import annotations

import json
import re
import sys
from pathlib import Path

MAX_DESCRIPTION = 1536
MAX_LINES = 120
USE_WHEN = "Use when"

KEY_RE = re.compile(r"^([A-Za-z_][\w-]*):(?:\s+(.*))?$")
REF_RE = re.compile(
    r"(?<![\w./-])(\$\{CLAUDE_PLUGIN_ROOT\}/|[\w./-]*?/)?"
    r"(references/[A-Za-z0-9_./-]+)"
)
EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\U00002600-\U000027BF\U00002B00-\U00002BFF"
    "\U0000FE0F\U0000200D\U000020E3]"
)
ASK_RUN_RE = re.compile(
    r"\b(?:ask|tell|have|get)\s+(?:the\s+|your\s+)?(?:user|developer|director|human)\s+(?:to\s+)?(?:run|execute)\b",
    re.IGNORECASE,
)
NEGATION_RE = re.compile(r"\b(?:never|not)\b|n't\b", re.IGNORECASE)
BANG_CMD_RES = (
    re.compile(r"`!\s+[A-Za-z./][^`]*`"),
    re.compile(r"(?m)^\s*(?:[-*]\s+|>\s*)?!\s+[A-Za-z./]\S*"),
    re.compile(r"\b(?:type|enter|prefix(?:ed)?\s+with)\s+`?!\s", re.IGNORECASE),
)


class FrontmatterError(ValueError):
    """Frontmatter is missing or cannot be parsed."""


def problem(skill: str, code: str, message: str, level: str = "error") -> dict:
    return {"skill": skill, "code": code, "level": level, "message": message}


def split_frontmatter(text: str) -> tuple[list[str], str]:
    """Return (frontmatter lines, body) or raise FrontmatterError."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise FrontmatterError("SKILL.md must start with a '---' frontmatter block")
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return lines[1:index], "\n".join(lines[index + 1:])
    raise FrontmatterError("frontmatter block has no closing '---'")


def unquote(value: str) -> str:
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in "'\"":
        inner = value[1:-1]
        return inner.replace("''", "'") if value[0] == "'" else inner.replace('\\"', '"')
    if value[:1] in "'\"":
        raise FrontmatterError(f"unterminated quoted value: {value[:40]}")
    return value


def check_plain(key: str, text: str) -> None:
    """Reject plain YAML text that a YAML parser would split or truncate."""
    if ": " in text or " #" in text or text.endswith(":"):
        raise FrontmatterError(
            f"'{key}' has ': ' or ' #' in an unquoted value; quote the value or use '>-'"
        )


def join_block(style: str, parts: list[str]) -> str:
    stripped = [part.strip() for part in parts]
    if style.startswith("|"):
        return "\n".join(stripped).strip()
    return " ".join(part for part in stripped if part).strip()


def parse_frontmatter(lines: list[str]) -> dict[str, str]:
    """Parse the YAML subset skills use: scalars, quoted, block and continued values.

    Nested values (lists, maps) are kept as their raw text.
    """
    data: dict[str, str] = {}
    key: str | None = None
    style = ""
    plain = False
    parts: list[str] = []
    for line in lines + ["__end__:"]:
        if not line.strip():
            if key is not None:
                parts.append("")
            continue
        if line.startswith("#"):
            continue
        if line[:1].isspace() or line.lstrip().startswith("- "):
            if key is None:
                raise FrontmatterError(f"indented line before any key: {line.strip()[:40]}")
            if plain:
                check_plain(key, line.strip())
            parts.append(line)
            continue
        match = KEY_RE.match(line)
        if not match:
            raise FrontmatterError(f"cannot parse frontmatter line: {line.strip()[:40]}")
        if key is not None:
            data[key] = join_block(style, parts)
        key, raw = match.group(1), (match.group(2) or "").strip()
        style, parts, plain = "", [], False
        if raw[:1] in "|>":
            style = raw
        elif raw:
            plain = raw[:1] not in "'\"[{"
            if plain:
                check_plain(key, raw)
            parts = [unquote(raw)]
    data.pop("__end__", None)
    return data


def check_frontmatter(skill_dir: Path, name: str, data: dict[str, str]) -> list[dict]:
    found: list[dict] = []
    for field in ("name", "description"):
        if not data.get(field):
            found.append(problem(name, f"{field}_missing", f"frontmatter needs a non-empty '{field}'"))
    if data.get("name") and data["name"] != skill_dir.name:
        found.append(problem(name, "name_mismatch",
                             f"name '{data['name']}' must equal the folder name '{skill_dir.name}'"))
    description = data.get("description", "")
    total = len(description) + len(data.get("when_to_use", ""))
    if total > MAX_DESCRIPTION:
        found.append(problem(name, "description_too_long",
                             f"description plus when_to_use is {total} characters; keep it at "
                             f"{MAX_DESCRIPTION} or fewer and move detail into the body"))
    if description and USE_WHEN not in description:
        found.append(problem(name, "missing_use_when",
                             "description must say what the skill does, then 'Use when ...' triggers"))
    allowed = data.get("allowed-tools", "")
    if re.search(r"(?<![\w(])Bash(?!\()", allowed):
        found.append(problem(name, "broad_allowed_tools",
                             "allowed-tools grants bare Bash; narrow it, for example Bash(factory *)",
                             level="warn"))
    return found


def resolve_reference(skill_dir: Path, plugin_root: Path | None, prefix: str, ref: str) -> bool:
    ref = ref.rstrip(".,;:)")
    if prefix.startswith("${"):
        return plugin_root is not None and (plugin_root / ref).is_file()
    if prefix:
        # Resolve the entire relative link. A filename in a different skill cannot satisfy it.
        parts = Path(prefix).parts
        if all(part == ".." for part in parts):
            return (skill_dir / prefix / ref).resolve().is_file()
        if len(parts) != 2 or parts[0] != ".." or ".." in Path(ref).parts:
            return False
        sibling = skill_dir.parent.resolve() / parts[1]
        try:
            target = (sibling / ref).resolve(strict=True)
        except (OSError, RuntimeError):
            return False
        return target.is_relative_to(sibling / "references") and target.is_file()
    candidates = [skill_dir / ref] + ([plugin_root / ref] if plugin_root else [])
    return any(path.is_file() for path in candidates)


def check_references(skill_dir: Path, plugin_root: Path | None, name: str, text: str) -> list[dict]:
    found: list[dict] = []
    seen: set[str] = set()
    for match in REF_RE.finditer(text):
        prefix, ref = match.group(1) or "", match.group(2).rstrip(".,;:)")
        link = prefix + ref
        if link in seen or ref.endswith("/") or text[match.end():match.end() + 1] == "<":
            continue
        seen.add(link)
        if not resolve_reference(skill_dir, plugin_root, prefix, ref):
            found.append(problem(name, "missing_reference",
                                 f"SKILL.md mentions {link}, which does not exist; create it "
                                 "or fix the path"))
    return found


def negated(text: str, start: int) -> bool:
    """True when the line before `start` forbids the phrase (never, not, don't)."""
    line_start = text.rfind("\n", 0, start) + 1
    return bool(NEGATION_RE.search(text[line_start:start]))


def check_prose(name: str, label: str, text: str) -> list[dict]:
    found: list[dict] = []
    emoji = EMOJI_RE.search(text)
    if emoji:
        line = text.count("\n", 0, emoji.start()) + 1
        found.append(problem(name, "emoji", f"{label}:{line} contains an emoji; remove it"))
    ask = next((m for m in ASK_RUN_RE.finditer(text) if not negated(text, m.start())), None)
    if ask:
        found.append(problem(name, "asks_to_run",
                             f"{label} says '{ask.group(0)}'; run the command yourself or report "
                             "what is blocked instead"))
    for pattern in BANG_CMD_RES:
        bang = pattern.search(text)
        if bang:
            found.append(problem(name, "asks_to_run",
                                 f"{label} suggests a '! <cmd>' prompt command "
                                 f"('{bang.group(0).strip()[:40]}'); run it yourself instead"))
            break
    return found


def plugin_name(plugin_root: Path) -> str:
    manifest = plugin_root / ".claude-plugin" / "plugin.json"
    try:
        return str(json.loads(manifest.read_text(encoding="utf-8")).get("name") or plugin_root.name)
    except (OSError, ValueError, AttributeError):
        return plugin_root.name


def case_mentions(case: Path, needles: tuple[str, ...]) -> bool:
    for path in case.rglob("*"):
        if not path.is_file():
            continue
        try:
            text = path.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError):
            continue
        if any(needle in text for needle in needles):
            return True
    return False


def check_evals(plugin_root: Path | None, name: str) -> list[dict]:
    missing = problem(name, "no_eval_cases",
                      f"no eval case for this skill; add evals/{name}-<case>/prompt.md with "
                      "positive and negative trigger cases and a behaviour case", level="warn")
    if plugin_root is None:
        return [missing]
    cases = [p.parent for p in sorted((plugin_root / "evals").glob("*/prompt.md"))]
    needles = (f"{plugin_name(plugin_root)}:{name}", f"skill: {name}")
    for case in cases:
        if case.name == name or case.name.startswith(f"{name}-") or case_mentions(case, needles):
            return []
    return [missing]


def lint_skill(skill_dir: Path, plugin_root: Path | None) -> list[dict]:
    name = skill_dir.name
    skill_md = skill_dir / "SKILL.md"
    try:
        text = skill_md.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError) as exc:
        return [problem(name, "unreadable", f"cannot read SKILL.md: {exc}")]
    try:
        front, _body = split_frontmatter(text)
        data = parse_frontmatter(front)
    except FrontmatterError as exc:
        return [problem(name, "frontmatter_invalid", str(exc))]
    found = check_frontmatter(skill_dir, name, data)
    line_count = len(text.splitlines())
    if line_count > MAX_LINES:
        found.append(problem(name, "too_long",
                             f"SKILL.md has {line_count} lines; keep it at {MAX_LINES} or fewer and "
                             "move step detail into references/<step>.md"))
    found += check_references(skill_dir, plugin_root, name, text)
    found += check_prose(name, "SKILL.md", text)
    for ref in sorted((skill_dir / "references").rglob("*.md")):
        try:
            ref_text = ref.read_text(encoding="utf-8")
        except (OSError, UnicodeDecodeError) as exc:
            found.append(problem(name, "unreadable", f"cannot read {ref.name}: {exc}"))
            continue
        found += check_prose(name, str(ref.relative_to(skill_dir)), ref_text)
    found += check_evals(plugin_root, name)
    return found


def lint_path(path: Path) -> list[dict]:
    if (path / "SKILL.md").is_file():
        parent = path.parent
        plugin_root = parent.parent if parent.name == "skills" else None
        return lint_skill(path, plugin_root)
    if (path / "skills").is_dir():
        found: list[dict] = []
        for skill_dir in sorted(p for p in (path / "skills").iterdir() if p.is_dir()):
            if (skill_dir / "SKILL.md").is_file():
                found += lint_skill(skill_dir, path)
            else:
                found.append(problem(skill_dir.name, "no_skill_md",
                                     f"{skill_dir} has no SKILL.md; add one or remove the folder"))
        return found
    if (path / ".claude-plugin" / "plugin.json").is_file():
        return []
    return [problem(str(path), "not_found",
                    "path is not a skill (SKILL.md) or a plugin (skills/ or .claude-plugin/plugin.json)")]


def main(argv: list[str]) -> int:
    if not argv:
        sys.stderr.write("usage: skill_lint.py <plugin-or-skill dir> [...]\n")
        return 2
    problems: list[dict] = []
    for arg in argv:
        problems += lint_path(Path(arg))
    ok = not any(p["level"] == "error" for p in problems)
    print(json.dumps({"ok": ok, "problems": problems}, indent=2, sort_keys=True))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
