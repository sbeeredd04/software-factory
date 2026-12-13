"""References in Markdown that no longer resolve: instruction files (C3) and other docs (C5).

From each file it reads relative links, backticked paths, backticked commands (`npm run X`,
`make X`, `python3 path`, `bash path`, `./path`), `@path` imports in CLAUDE.md, and backticked
calls such as `load_config()`. A path is judged only when it is plainly a path in this repo:
its first part exists here, or it sits beside the doc. Placeholders (`<id>`, `*`, `{a,b}`, `$X`),
absolute and home paths, URLs, git-ignored paths and package names (`org/repo`, `@scope/pkg`)
are left alone. A call is flagged only when its name appears in no source file and is not a
builtin. CHANGELOG files are skipped: they name removed things on purpose.
"""

from __future__ import annotations

import builtins
import re
import subprocess
from pathlib import Path

from factory_cli import facts

INSTRUCTION = re.compile(r"(?:\A|/)(?:CLAUDE|AGENTS)\.md\Z|\A\.claude/(?:skills|commands|agents)/.*\.md\Z")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
TICK = re.compile(r"`([^`\n]+)`")
IMPORT = re.compile(r"(?:\A|\s)@([\w./-]+\.\w+)")
FENCE = re.compile(r"\A\s*(```|~~~)")
CALL = re.compile(r"\A([A-Za-z_][\w]*(?:\.[A-Za-z_]\w*)*)\(\)\Z")
RULE = re.compile(r"\b(always|never|must|do not|don't|only)\b", re.I)
EXTS = {".py", ".js", ".ts", ".tsx", ".md", ".json", ".toml", ".yml", ".yaml", ".sh", ".go", ".rs", ".txt", ".cfg",
        ".ini", ".lock", ".mjs", ".cjs", ".html", ".css"}
SOURCE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".rb", ".java", ".sh"}
JS_GLOBALS = {"console", "JSON", "Math", "Object", "Array", "Promise", "require", "fetch", "setTimeout", "process",
              "describe", "it", "test", "expect", "module", "window", "document"}
HEADING = re.compile(r"^#{1,6}\s+(.+?)\s*#*$", re.M)


def _ignored(project: Path, rel: str) -> bool:
    try:
        return subprocess.run(["git", "-C", str(project), "check-ignore", "-q", "--", rel],
                              capture_output=True, check=False).returncode == 0
    except OSError:
        return False


def _slug(text: str) -> str:
    text = re.sub(r"[^\w\s-]", "", text.replace("`", "").lower())
    return re.sub(r"\s+", "-", text).strip("-")


class Repo:
    def __init__(self, project: Path, files: list[str]) -> None:
        self.project = project
        self.files = files
        self.tops = {f.split("/", 1)[0] for f in files} | {p.name for p in project.iterdir()} if project.is_dir() else set()
        self._source: str | None = None
        self.scripts = ((facts.package_json(project) or {}).get("scripts") or {})
        self.makefile = facts.read_text(project / "Makefile")

    def source_text(self) -> str:
        if self._source is None:
            parts = [facts.read_text(self.project / f) or "" for f in self.files if Path(f).suffix in SOURCE]
            self._source = "\n".join(parts)
        return self._source


def _placeholder(token: str) -> bool:
    return bool(re.search(r"[<>{}*$~|]|\s", token)) or token.startswith(("/", "http:", "https:", "@", "-"))


def _path_problem(repo: Repo, doc: str, token: str) -> str | None:
    """'missing' when token is plainly a repo path that does not exist; None otherwise."""
    token = re.sub(r":\d+(?:-\d+)?\Z", "", token.rstrip(".,;:"))
    if _placeholder(token) or ("/" not in token and Path(token).suffix not in EXTS):
        return None
    if "/" not in token:
        return None  # a bare file name may live anywhere; not judged
    beside = (Path(doc).parent / token).as_posix()
    first = token.split("/", 1)[0]
    rooted = first in repo.tops or first in (".", "..")
    near = (repo.project / Path(doc).parent / first).exists() and Path(doc).parent.as_posix() != "."
    if not (rooted or near):
        return None
    for candidate in (token, beside):
        path = (repo.project / candidate)
        if path.exists() or path.resolve().exists():
            return None
    if _ignored(repo.project, token) or _ignored(repo.project, beside):
        return None
    return "missing"


def _command_problem(repo: Repo, doc: str, command: str) -> str | None:
    words = command.split()
    if len(words) >= 3 and words[0] in ("npm", "pnpm") and words[1] == "run" or (len(words) == 2 and words[0] == "yarn"
                                                                                  and words[1] not in ("install", "add")):
        script = words[-1] if words[0] != "yarn" else words[1]
        if (repo.project / "package.json").is_file() and script not in repo.scripts:
            return f"package.json has no script {script!r}"
    if words[:2] == ["npm", "test"] and (repo.project / "package.json").is_file() and "test" not in repo.scripts:
        return "package.json has no test script"
    if len(words) == 2 and words[0] == "make" and repo.makefile is not None and re.fullmatch(r"[\w.-]+", words[1]):
        if not re.search(rf"^{re.escape(words[1])}\s*:", repo.makefile, re.M):
            return f"Makefile has no target {words[1]!r}"
    if len(words) >= 2 and words[0] in ("python", "python3", "bash", "sh", "node") and not words[1].startswith("-"):
        return "script not found" if _path_problem(repo, doc, words[1]) else None
    if words and words[0].startswith("./") and _path_problem(repo, doc, words[0][2:]):
        return "script not found"
    return None


def _call_problem(repo: Repo, token: str) -> bool:
    match = CALL.match(token)
    if not match:
        return False
    parts = match.group(1).split(".")
    name = parts[-1]
    if parts[0] in JS_GLOBALS or hasattr(builtins, name) or not repo.source_text():
        return False
    return re.search(rf"\b{re.escape(name)}\b", repo.source_text()) is None


def _anchor_problem(repo: Repo, doc: str, target: str, anchor: str) -> bool:
    linked = repo.project / (Path(doc).parent / target if target else doc)
    text = facts.read_text(linked) if linked.suffix == ".md" else None
    return text is not None and _slug(anchor) not in {_slug(h) for h in HEADING.findall(text)}


def scan_doc(repo: Repo, doc: str, instruction: bool) -> list[dict]:
    text = facts.read_text(repo.project / doc)
    if text is None:
        return []
    findings: list[dict] = []
    fenced = False
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        def add(rule: str, confidence: str, summary: str) -> None:
            findings.append({"path": doc, "line": number, "rule": rule, "confidence": confidence, "summary": summary})
        if fenced:
            problem = _command_problem(repo, doc, line.strip().lstrip("$ ").strip())
            if problem:
                add("dead_command", "high", f"{line.strip()}: {problem}")
            continue
        for raw in LINK.findall(line):
            if raw.startswith(("http://", "https://", "mailto:")) or _placeholder(raw.split("#")[0] or "x"):
                continue
            target, _, anchor = raw.partition("#")
            target_path = (Path(doc).parent / target).as_posix() if target else doc
            if target and not (repo.project / target_path).exists():
                add("dead_link", "high", f"link target {raw} does not exist")
            elif anchor and _anchor_problem(repo, doc, target, anchor):
                add("dead_anchor", "medium", f"no heading for #{anchor} in {target_path}")
        for token in TICK.findall(line):
            token = token.strip()
            if " " in token:
                problem = _command_problem(repo, doc, token)
                if problem:
                    add("dead_command", "high", f"{token}: {problem}")
            elif _path_problem(repo, doc, token):
                add("stale_path", "high", f"{token} does not exist")
            elif _call_problem(repo, token):
                add("removed_symbol", "medium", f"{token} is defined nowhere in the source")
        if instruction and Path(doc).name == "CLAUDE.md":
            for ref in IMPORT.findall(line):
                if not (repo.project / Path(doc).parent / ref).exists() and not (repo.project / ref).exists():
                    add("stale_import", "high", f"@{ref} does not exist")
    return findings


def rules(project: Path, docs: list[str]) -> list[dict]:
    """Instruction lines that state a rule, for the skill to pair contradictions and duplicates."""
    found = []
    for doc in docs:
        for number, line in enumerate((facts.read_text(project / doc) or "").splitlines(), 1):
            if RULE.search(line) and len(line.strip()) > 12:
                found.append({"path": doc, "line": number, "text": line.strip()[:200]})
    return found


def duplicates(found: list[dict]) -> list[dict]:
    seen: dict[str, dict] = {}
    dupes = []
    for item in found:
        key = re.sub(r"\W+", " ", item["text"].lower()).strip()
        if key in seen and seen[key]["path"] != item["path"]:
            first = seen[key]
            dupes.append({"path": item["path"], "line": item["line"], "rule": "duplicate_rule", "confidence": "medium",
                          "summary": f"same rule as {first['path']}:{first['line']}",
                          "cites": [{"path": first["path"], "line": first["line"]},
                                    {"path": item["path"], "line": item["line"]}]})
        seen.setdefault(key, item)
    return dupes


def split_docs(files: list[str]) -> tuple[list[str], list[str]]:
    docs = [f for f in files if f.endswith(".md") and not f.startswith(".factory/")
            and not re.search(r"(?:\A|/)CHANGELOG[^/]*\Z", f, re.I)]
    instructions = [f for f in docs if INSTRUCTION.search(f)]
    return instructions, [f for f in docs if f not in instructions]


def collect(project: Path, files: list[str], instruction: bool) -> dict:
    instructions, others = split_docs(files)
    repo = Repo(project, files)
    docs = instructions if instruction else others
    findings = [f for doc in docs for f in scan_doc(repo, doc, instruction)]
    out: dict = {"docs": docs, "findings": findings}
    if instruction:
        found = rules(project, docs)
        out["rules"] = found
        out["findings"] += duplicates(found)
        out["always_loaded_bytes"] = sum((project / d).stat().st_size for d in docs
                                         if Path(d).name == "CLAUDE.md" and d.count("/") <= 1)
    return out
