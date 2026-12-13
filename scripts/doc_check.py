#!/usr/bin/env python3
"""Doc checks for scripts/check.sh. Stdlib only.

Fails when any of these is wrong:

- A relative Markdown link or heading anchor does not resolve. Remote URLs are
  not fetched.
- A marked skill-name list does not match the skill directories, or a plugin
  skill tree has no marked list.
- The marked CLI table does not match `factory --help`.
- A file is over its line budget. Each `SKILL.md` is at most 120 lines.
  `CLAUDE.md` is at most 200.
"""

from __future__ import annotations

import argparse
import re
import subprocess
import sys
from pathlib import Path
from urllib.parse import unquote

SKIP_PREFIXES: tuple[str, ...] = ()
SKIP_PARTS = ("/evals/",)

SKILL_MARKER = re.compile(
    r"<!--\s*check:skills\s+(\S+)\s*-->(.*?)<!--\s*/check:skills\s*-->",
    re.DOTALL,
)
CLI_MARKER = re.compile(
    r"<!--\s*check:cli\s*-->(.*?)<!--\s*/check:cli\s*-->",
    re.DOTALL,
)
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)|!\[[^\]]*\]\(([^)\s]+)\)")
BACKTICK = re.compile(r"`([^`]+)`")
HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*$", re.MULTILINE)
PLACEHOLDER = re.compile(r"^[A-Z][A-Z0-9]*$")
BRACE_GROUP = re.compile(r"\{([a-z0-9][a-z0-9,-]*)\}")

ALWAYS_BUDGETS = {"CLAUDE.md": 200}
SKILL_BUDGET = 120


def markdown_files(root: Path) -> list[Path]:
    """Tracked and untracked Markdown, skipping fixture trees."""
    proc = subprocess.run(
        ["git", "ls-files", "-z", "--cached", "--others", "--exclude-standard", "--", "*.md"],
        cwd=root,
        check=True,
        capture_output=True,
    )
    names = [name for name in proc.stdout.decode("utf-8").split("\0") if name]
    kept = []
    for name in names:
        if (SKIP_PREFIXES and name.startswith(SKIP_PREFIXES)) or any(part in f"/{name}" for part in SKIP_PARTS):
            continue
        path = root / name
        if path.is_file():
            kept.append(path)
    return kept


def _slug(text: str) -> str:
    text = re.sub(r"<[^>]+>", "", text)
    text = text.replace("`", "")
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text, flags=re.UNICODE)
    return re.sub(r"\s+", "-", text).strip("-")


def _headings(text: str) -> set[str]:
    return {_slug(match.group(2)) for match in HEADING.finditer(text)}


def check_links(root: Path, files: list[Path]) -> list[str]:
    """Relative links and heading anchors resolve. Remote URLs are left alone."""
    problems = []
    texts = {path: path.read_text(encoding="utf-8") for path in files}
    for path, text in texts.items():
        rel = path.relative_to(root).as_posix()
        for match in LINK.finditer(text):
            raw = match.group(1) or match.group(2)
            if raw.startswith(("http://", "https://", "mailto:")):
                continue
            target, _, anchor = raw.partition("#")
            target = unquote(target)
            if target:
                dest = (path.parent / target).resolve()
                try:
                    dest.relative_to(root.resolve())
                except ValueError:
                    problems.append(f"link leaves the repo: {rel} -> {raw}")
                    continue
                if not dest.exists():
                    problems.append(f"broken link: {rel} -> {raw}")
                    continue
                linked = dest
            else:
                linked = path
            if anchor and linked.is_file():
                try:
                    body = texts.get(linked) or linked.read_text(encoding="utf-8")
                except (OSError, UnicodeDecodeError):
                    problems.append(f"unreadable link target: {rel} -> {raw}")
                    continue
                if _slug(anchor) not in _headings(body) and anchor not in _headings(body):
                    problems.append(f"broken anchor: {rel} -> {raw}")
    return problems


def _skill_names(root: Path, rel: str) -> set[str]:
    base = root / rel
    if not base.is_dir():
        return set()
    return {path.name for path in base.iterdir() if (path / "SKILL.md").is_file()}


def _marked_names(body: str) -> set[str]:
    names = set(BACKTICK.findall(body))
    for group in re.findall(r"\{([a-z0-9,-]+)\}", body):
        names.update(part for part in group.split(",") if part)
    return {name for name in names if re.fullmatch(r"[a-z0-9-]+", name)}


def check_skills(root: Path, files: list[Path]) -> list[str]:
    problems = []
    covered: set[str] = set()
    for path in files:
        text = path.read_text(encoding="utf-8")
        rel = path.relative_to(root).as_posix()
        for match in SKILL_MARKER.finditer(text):
            directory = match.group(1).strip("/")
            covered.add(directory)
            expected = _skill_names(root, directory)
            found = _marked_names(match.group(2))
            if not expected:
                problems.append(f"skill marker has no directory: {rel} -> {directory}")
                continue
            if found != expected:
                problems.append(
                    f"skill names != {directory}: doc has {sorted(found)}, tree has {sorted(expected)}"
                )
    plugins = root / "plugins"
    if plugins.is_dir():
        for plugin in sorted(plugins.iterdir()):
            skills = plugin / "skills"
            if skills.is_dir() and any(skills.glob("*/SKILL.md")):
                rel = f"plugins/{plugin.name}/skills"
                if rel not in covered:
                    problems.append(f"no skill-name marker for {rel}")
    return problems


def _help_choices(text: str) -> set[str]:
    match = BRACE_GROUP.search(text)
    if not match:
        return set()
    return set(match.group(1).split(","))


def _cli_from_table(body: str) -> tuple[set[str], dict[str, set[str]]]:
    commands: set[str] = set()
    subs: dict[str, set[str]] = {}
    for line in body.splitlines():
        if not line.startswith("|") or re.match(r"\|\s*-+", line):
            continue
        cells = [cell.strip() for cell in line.strip().strip("|").split("|")]
        if not cells or cells[0] in {"Command", ""}:
            continue
        for span in BACKTICK.findall(cells[0]):
            words = []
            for token in span.split():
                token = token.strip("[].,")
                if not token or token.startswith("-") or PLACEHOLDER.match(token):
                    continue
                if token.endswith("..."):
                    continue
                words.append(token)
            if not words:
                continue
            commands.add(words[0])
            if len(words) > 1:
                subs.setdefault(words[0], set()).add(words[1])
    return commands, subs


def factory_help(root: Path, args: list[str]) -> str:
    proc = subprocess.run(
        [sys.executable, str(root / "plugins/factory/bin/factory"), *args, "--help"],
        cwd=root,
        check=False,
        capture_output=True,
        text=True,
    )
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or proc.stdout.strip() or "factory --help failed")
    return proc.stdout


def check_cli(root: Path, files: list[Path], help_text) -> list[str]:
    """help_text(args) returns the help for `factory <args> --help`."""
    problems = []
    blocks = []
    for path in files:
        text = path.read_text(encoding="utf-8")
        for match in CLI_MARKER.finditer(text):
            blocks.append((path.relative_to(root).as_posix(), match.group(1)))
    if len(blocks) != 1:
        return [f"expected one <!-- check:cli --> block, found {len(blocks)}"]
    where, body = blocks[0]
    try:
        top_help = help_text([])
    except RuntimeError as exc:
        return [f"factory --help failed: {exc}"]
    expected = _help_choices(top_help)
    found, subs = _cli_from_table(body)
    if found != expected:
        problems.append(
            f"CLI names != factory --help ({where}): doc {sorted(found)} help {sorted(expected)}"
        )
    for command in sorted(expected):
        try:
            sub_help = help_text([command])
        except RuntimeError as exc:
            problems.append(f"factory {command} --help failed: {exc}")
            continue
        expected_subs = _help_choices(sub_help)
        found_subs = subs.get(command, set())
        if found_subs != expected_subs:
            problems.append(
                f"CLI subcommands != factory {command} --help: "
                f"doc {sorted(found_subs)} help {sorted(expected_subs)}"
            )
    return problems


def _count(path: Path) -> int:
    return len(path.read_text(encoding="utf-8").splitlines())


def check_budgets(root: Path) -> list[str]:
    problems = []
    for rel, limit in ALWAYS_BUDGETS.items():
        path = root / rel
        if path.is_file() and _count(path) > limit:
            problems.append(f"over line budget: {rel} has {_count(path)} lines, limit {limit}")
    plugins = root / "plugins"
    if plugins.is_dir():
        for path in sorted(plugins.glob("*/skills/*/SKILL.md")):
            count = _count(path)
            if count > SKILL_BUDGET:
                rel = path.relative_to(root).as_posix()
                problems.append(f"over line budget: {rel} has {count} lines, limit {SKILL_BUDGET}")
    return problems


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Check docs against the tree and the CLI")
    parser.add_argument("--root", type=Path, default=Path(__file__).resolve().parent.parent)
    args = parser.parse_args(argv)
    root = args.root.resolve()
    files = markdown_files(root)
    problems: list[str] = []
    problems.extend(check_links(root, files))
    problems.extend(check_skills(root, files))
    problems.extend(check_cli(root, files, lambda extra: factory_help(root, extra)))
    problems.extend(check_budgets(root))
    if problems:
        for problem in problems:
            print(problem)
        return 1
    print(f"doc checks passed ({len(files)} markdown files)")
    return 0


if __name__ == "__main__":
    sys.exit(main())
