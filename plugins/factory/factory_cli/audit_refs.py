"""References in Markdown that no longer resolve: instruction files (C3) and other docs (C5).

Greppable classes only; each match is a candidate the audit skill judges. From each file it reads
relative links and anchors, backticked paths, backticked commands (`npm run X`, `make X`,
`python3 path`, `bash path`, `./path`) and `@path` imports in CLAUDE.md. A path is judged when
its first part exists here, it sits beside the doc, or it names a file (`dir/name.ext`) under a
top directory that no longer exists. Placeholders (`<id>`, `*`, `{a,b}`, `$X`,
`path/to/...`), absolute and home paths, URLs, build output, git-ignored paths and package
names (`org/repo`, `@scope/pkg`) are left alone. CLI subcommands and flags named in docs are
checked by `audit_cli`. Claims that need reading (removed functions, props, wrong facts) are
the model's. CHANGELOG files are skipped: they name removed things on purpose.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

from factory_cli import audit_cli, facts

INSTRUCTION = re.compile(r"(?:\A|/)(?:CLAUDE|AGENTS)\.md\Z|\A\.claude/(?:skills|commands|agents)/.*\.md\Z")
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(([^)\s]+)\)")
TICK = re.compile(r"`([^`\n]+)`")
IMPORT = re.compile(r"(?:\A|\s)@([\w./-]+\.\w+)")
FENCE = re.compile(r"\A\s*(```|~~~)")
CALL = re.compile(r"\A([A-Za-z_$][\w$]*(?:\.[A-Za-z_$][\w$]*)*)(\([^()]*\))?\Z")
RULE = re.compile(r"\b(always|never|must|do not|don't|only)\b", re.I)
EXTS = {".py", ".js", ".ts", ".tsx", ".md", ".json", ".toml", ".yml", ".yaml", ".sh", ".go", ".rs", ".txt", ".cfg",
        ".ini", ".lock", ".mjs", ".cjs", ".html", ".css"}
SOURCE = {".py", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".go", ".rs", ".rb", ".java", ".sh", ".kt", ".cs",
          ".php", ".swift", ".c", ".h", ".cpp"}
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
        self._surface: audit_cli.Surface | None = None
        self.scripts = _all_scripts(project, files)
        self.makefile = facts.read_text(project / "Makefile")
        self.dirs = {f"/{part}/" for f in files for part in f.split("/")[:-1]}

    def surface(self) -> audit_cli.Surface:
        if self._surface is None:
            self._surface = audit_cli.Surface.build(self.project, self.files)
        return self._surface


def _all_scripts(project: Path, files: list[str]) -> set[str] | None:
    """Script names across every tracked package.json (a monorepo has several), or None when there is none."""
    found: set[str] | None = None
    for rel in files:
        if Path(rel).name == "package.json" and "node_modules/" not in rel:
            doc = facts.package_json(project / Path(rel).parent) or {}
            found = (found or set()) | set((doc.get("scripts") or {}).keys())
    return found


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
    rootless = re.search(r"\.[A-Za-z][A-Za-z0-9]{0,4}\Z", token) is not None and audit_cli.missing_rootless(token) and f"/{first}/" not in repo.dirs
    if not (rooted or near or rootless):
        return None
    tail = token.removeprefix("./")
    if any(f == tail or f.endswith("/" + tail) for f in repo.files):
        return None  # relative to a nested folder (a plugin, a skill), not the repo root
    for candidate in (token, beside):
        path = (repo.project / candidate)
        if path.exists() or path.resolve().exists():
            return None
    if _ignored(repo.project, token) or _ignored(repo.project, beside):
        return None
    return "missing"


def _command_problem(repo: Repo, doc: str, command: str) -> str | None:
    words = command.split()
    has_package = repo.scripts is not None
    if len(words) >= 3 and words[0] in ("npm", "pnpm") and words[1] == "run" or (len(words) == 2 and words[0] == "yarn"
                                                                                  and words[1] not in ("install", "add")):
        script = words[2] if words[0] != "yarn" else words[1]
        if has_package and script not in repo.scripts:
            return f"no package.json has a script {script!r}"
    if words[:2] == ["npm", "test"] and has_package and "test" not in repo.scripts:
        return "package.json has no test script"
    if len(words) == 2 and words[0] == "make" and repo.makefile is not None and re.fullmatch(r"[\w.-]+", words[1]):
        if not re.search(rf"^{re.escape(words[1])}\s*:", repo.makefile, re.M):
            return f"Makefile has no target {words[1]!r}"
    if len(words) >= 2 and words[0] in ("python", "python3", "bash", "sh", "node") and not words[1].startswith("-"):
        return "script not found" if _path_problem(repo, doc, words[1]) else None
    if words and words[0].startswith("./") and _path_problem(repo, doc, words[0][2:]):
        return "script not found"
    return None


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
    surface = repo.surface()
    names_cli = any(re.search(rf"(?<![\w-]){re.escape(c)}(?![\w-])", text) for c in surface.clis)
    for number, line in enumerate(text.splitlines(), 1):
        if FENCE.match(line):
            fenced = not fenced
            continue
        def add(rule: str, confidence: str, summary: str) -> None:
            item = {"path": doc, "line": number, "rule": rule, "confidence": confidence, "summary": summary}
            if item not in findings:
                findings.append(item)
        if fenced:
            command = line.strip().lstrip("$ ").strip()
            problem = _command_problem(repo, doc, command)
            if problem:
                add("dead_command", "high", f"{line.strip()}: {problem}")
            columns = re.search(r"\S\s{2,}\S", command)  # an aligned listing, not a command line
            for rule, confidence, summary in surface.command_problems(audit_cli.invocation(command)) if command and not columns else []:
                add(rule, confidence, summary)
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
            if re.fullmatch(r"--[a-z0-9][\w-]*(?:=\S*)?", token):
                other_tool = re.search(r"\b(?:git|pytest|npm|pnpm|yarn|pip|docker|cargo|node|python3?|make|uv|poetry)\b", line)
                if names_cli and surface.flags and not other_tool and not surface.known_flag(token):
                    add("unknown_flag", "medium", f"{token} is declared nowhere in the source")
            elif " " in token and not CALL.match(token):
                problem = _command_problem(repo, doc, token)
                if problem:
                    add("dead_command", "high", f"{token}: {problem}")
                for rule, confidence, summary in surface.command_problems(audit_cli.invocation(token)):
                    add(rule, confidence, summary)
            elif _path_problem(repo, doc, token):
                add("stale_path", "high", f"{token} does not exist")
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
