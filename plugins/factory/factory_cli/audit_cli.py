"""Doc claims about a repo's own command line and components, checked against the source.

`Surface.build` reads, without running anything: the CLI names the repo installs (pyproject
`[project.scripts]`, setup.py `console_scripts`, package.json `bin`); the flags the source
declares (`"--name"` literals for argparse, click, commander and the like, plus quoted option
names); the subcommands it declares (argparse `add_parser`, click and typer `@x.command`,
commander and yargs `.command("x")`, `case "x":` dispatch); and React component props
(destructured parameters and `Props` types). Docs are then judged:

- `unknown_subcommand` (high): `<cli> x` where the CLI declares subcommands and none is `x`.
- `unknown_flag` (high): `<cli> ... --x`, or a backticked `--x` in a doc that names the CLI, where
  the source never spells `--x` or `"x"`.
- `unknown_prop` (medium): `<Comp x=...>` in a doc, a backticked `x` called a prop, or a props
  table row under a component's heading, where the component's props are fully known and lack `x`.
"""

from __future__ import annotations

import re
from pathlib import Path

from factory_cli import facts

CODE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".rb", ".sh"}
FLAG_LITERAL = re.compile(r"(?<![\w-])--([a-z0-9][\w-]*)")
QUOTED = re.compile(r"\b(?:option|options|add_argument|addOption|flag|boolean|string|number|alias|dest)\s*[(=]\s*[\"'`]([a-z][\w-]*)[\"'`]|"
                    r"^\s*[\"']?([a-z][\w-]*)[\"']?\s*:\s*\{[^}\n]*\b(?:type|alias|describe|default|boolean)\b", re.M)
SUBCOMMAND = [re.compile(p) for p in (
    r"add_parser\(\s*[\"']([\w-]+)[\"']",
    r"\.command\(\s*[\"'`]([\w-]+)",
    r"\.(?:command|group|add_command)\([^)]*\bname\s*=\s*[\"']([\w-]+)[\"']",
    r"\bname\s*=\s*[\"']([\w-]+)[\"']\s*\)\s*\n\s*def\b",
    r"\bcase\s+[\"']([\w-]+)[\"']\s*:",
    r"\bcommand\s*(?:==|===)\s*[\"']([\w-]+)[\"']",
)]
DECORATED_COMMAND = re.compile(r"@\w+\.command\(\s*\)\s*\n(?:\s*@.*\n)*\s*(?:async\s+)?def\s+(\w+)")
COMPONENT = re.compile(r"(?:function\s+([A-Z]\w*)\s*(?:<[^>]*>)?\s*\(|(?:const|let)\s+([A-Z]\w*)\s*(?::[^=]+)?=\s*"
                       r"(?:React\.)?(?:memo\(|forwardRef\()?\s*(?:function\s*\w*)?\s*\()\s*(\{[^)]*?\})?\s*(?:\w+\s*)?(?::\s*([A-Z]\w*))?")
TYPE_BODY = re.compile(r"(?:interface\s+(\w+)(?:<[^>]*>)?(?:\s+extends\s+[^{]+)?\s*|type\s+(\w+)(?:<[^>]*>)?\s*=\s*)\{")
SKIP_PROPS = {"key", "ref", "children", "className", "style", "id"}
OUTPUT_DIRS = ("dist/", "build/", "out/", "coverage/", "node_modules/", "target/", ".venv/", "venv/")


def _braced(text: str, start: int) -> str:
    depth = 0
    for index in range(start, len(text)):
        depth += {"{": 1, "}": -1}.get(text[index], 0)
        if depth == 0:
            return text[start + 1:index]
    return text[start + 1:]


def _top_keys(body: str) -> set[str] | None:
    """Top-level keys of a destructure or type body; None when a spread makes the set open."""
    depth, keys, token = 0, set(), ""
    for char in body.replace("=>", "  ") + ",":
        if char in "{[(<":
            depth += 1
        elif char in "}])>":
            depth -= 1
        if depth == 0 and char in ",;\n":
            token = token.strip()
            if token.startswith("..."):
                return None
            match = re.match(r"(?:readonly\s+)?['\"]?([A-Za-z_$][\w$-]*)", token)
            if match:
                keys.add(match.group(1))
            token = ""
        elif depth == 0 or (depth == 1 and char in "{[(<"):
            token += char if depth == 0 else ""
    return keys


class Surface:
    def __init__(self) -> None:
        self.clis: set[str] = set()
        self.flags: set[str] = set()
        self.quoted: set[str] = set()
        self.subcommands: set[str] = set()
        self.props: dict[str, set[str] | None] = {}
        self.scripts: set[str] = set()

    @classmethod
    def build(cls, project: Path, files: list[str]) -> "Surface":
        surface = cls()
        surface._clis(project)
        types: dict[str, set[str] | None] = {}
        pending: list[tuple[str, str]] = []
        for rel in files:
            if Path(rel).suffix not in CODE or rel.startswith(".factory/"):
                continue
            text = facts.read_text(project / rel) or ""
            surface.flags |= set(FLAG_LITERAL.findall(text))
            surface.quoted |= {a or b for a, b in QUOTED.findall(text)}
            surface.scripts.add(rel)
            for pattern in SUBCOMMAND:
                surface.subcommands |= set(pattern.findall(text))
            surface.subcommands |= {n.replace("_", "-") for n in DECORATED_COMMAND.findall(text)}
            surface.subcommands |= set(DECORATED_COMMAND.findall(text))
            if Path(rel).suffix in (".tsx", ".jsx", ".ts", ".js"):
                for match in TYPE_BODY.finditer(text):
                    types[match.group(1) or match.group(2)] = _top_keys(_braced(text, match.end() - 1))
                for match in COMPONENT.finditer(text):
                    name = match.group(1) or match.group(2)
                    if match.group(3):
                        surface.props[name] = _top_keys(match.group(3)[1:-1])
                    elif match.group(4):
                        pending.append((name, match.group(4)))
                    else:
                        surface.props.setdefault(name, None)
        for name, type_name in pending:
            surface.props[name] = types.get(type_name)
        for name, keys in list(surface.props.items()):
            if keys is not None and f"{name}Props" in types and types[f"{name}Props"] is not None:
                surface.props[name] = keys | types[f"{name}Props"]
        return surface

    def _clis(self, project: Path) -> None:
        scripts = facts.read_toml(project / "pyproject.toml") or {}
        self.clis |= set(((scripts.get("project") or {}).get("scripts") or {}).keys())
        self.clis |= set((((scripts.get("tool") or {}).get("poetry") or {}).get("scripts") or {}).keys())
        setup = facts.read_text(project / "setup.py") or ""
        self.clis |= set(re.findall(r"[\"']([\w-]+)\s*=\s*[\w.]+:\w+", setup))
        doc = facts.package_json(project) or {}
        binary = doc.get("bin")
        if isinstance(binary, dict):
            self.clis |= set(binary)
        elif isinstance(binary, str) and isinstance(doc.get("name"), str):
            self.clis.add(doc["name"].split("/")[-1])

    def known_flag(self, flag: str) -> bool:
        name = flag.lstrip("-").split("=", 1)[0]
        base = name[3:] if name.startswith("no-") else name
        return any(n in self.flags or n in self.quoted or n.replace("-", "_") in self.quoted for n in (name, base))

    def command_problems(self, words: list[str]) -> list[tuple[str, str, str]]:
        """(rule, confidence, summary) for an invocation of one of this repo's CLIs."""
        if not words or (words[0] not in self.clis and words[0].removeprefix("./") not in self.scripts):
            return []
        found = []
        rest = words[1:]
        first = next((w for w in rest if not w.startswith("-")), None)
        if first and self.subcommands and re.fullmatch(r"[a-z][\w-]*", first) and first not in self.subcommands \
                and rest.index(first) == 0:
            found.append(("unknown_subcommand", "high", f"{words[0]} has no subcommand {first!r}"))
        for word in rest:
            if re.fullmatch(r"--[a-z0-9][\w-]*(?:=.*)?", word) and not self.known_flag(word) and word not in ("--help", "--version"):
                found.append(("unknown_flag", "high", f"{words[0]} has no flag {word.split('=')[0]}"))
        return found


def invocation(command: str) -> list[str]:
    """The words of a command line, with `npx`, `python -m` and a leading `$` removed."""
    words = command.strip().lstrip("$ ").split()
    if words[:1] == ["npx"]:
        words = words[1:]
    if len(words) >= 3 and words[0] in ("python", "python3") and words[1] == "-m":
        words = [words[2].replace("_", "-")] + words[3:]
    elif len(words) >= 2 and words[0] in ("python", "python3", "node", "bash", "sh", "deno", "bun", "tsx", "ts-node"):
        words = words[1:]
    return words


def doc_component_problems(surface: Surface, line: str) -> list[tuple[str, str]]:
    """(prop, component) pairs for JSX usages on one doc line naming props a component lacks."""
    found = []
    for match in re.finditer(r"<([A-Z]\w*)\s+([^<>]*?)/?>", line):
        keys = surface.props.get(match.group(1))
        if not keys:
            continue
        attrs = match.group(2)
        for _ in range(3):
            attrs = re.sub(r"\{[^{}]*\}|\"[^\"]*\"|'[^']*'", " ", attrs)
        for prop in re.findall(r"(?:\A|\s)([A-Za-z_][\w-]*)", attrs):
            if prop not in keys and prop not in SKIP_PROPS and not prop.startswith(("data-", "aria-")):
                found.append((prop, match.group(1)))
    return found


def missing_rootless(token: str) -> bool:
    """True for a path-like token whose top directory is absent but is not plainly a placeholder."""
    first = token.split("/", 1)[0]
    return ("/" in token and re.fullmatch(r"[\w-]+", first) is not None and not token.startswith(OUTPUT_DIRS)
            and first not in ("path", "your", "my", "some", "example", "foo"))
