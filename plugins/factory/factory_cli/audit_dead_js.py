"""Dead JavaScript and TypeScript code for audit kind `deadcode`, found without a model.

Definitions: `function name`, `const name = (...) =>` and `class Name`, at any indent. Comments are
removed before anything is counted, so a name in a comment or in commented-out code is not a use.
Export lists (`module.exports = {a, b}`, `exports.a = a`, `export { a }`) declare exports and are
not uses. A definition is dead when its name appears nowhere else; exported ones are medium. A
default export is alive when another file imports its module. `unreferenced_module` (medium): a
file that exports something and that no other file imports or requires, that is not an entry
(package.json main, bin, exports or scripts, index, config, test and framework route files, or a
file a non-JS file names). Doubt: a name in quotes, a name a built lookup (`handlers["on" + x]`)
can reach, and every file under a directory a built import (`import("./widgets/" + w)`) loads.
"""

from __future__ import annotations

import posixpath
import re
from pathlib import Path

from factory_cli import facts

JS = {".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx"}
DEF = re.compile(r"^\s*(export\s+(?:default\s+)?)?(?:async\s+)?function\s*\*?\s+([A-Za-z_$][\w$]*)|"
                 r"^\s*(export\s+)?(?:const|let|var)\s+([A-Za-z_$][\w$]*)\s*=\s*(?:async\s*)?"
                 r"(?:function\b|\([^)]*\)\s*(?::\s*[^=]+)?=>|[A-Za-z_$][\w$]*\s*=>)|"
                 r"^\s*(export\s+(?:default\s+)?)?class\s+([A-Za-z_$][\w$]*)")
EXPORT_LIST = re.compile(r"module\.exports\s*=\s*\{[^{}]*\}|export\s*\{[^{}]*\}(?!\s*from)|"
                         r"(?:module\.)?exports\.([A-Za-z_$][\w$]*)\s*=\s*\1\b|module\.exports\s*=\s*[A-Za-z_$][\w$]*\s*;?$|"
                         r"export\s+default\s+[A-Za-z_$][\w$]*\s*;?$", re.M)
EXPORTS = re.compile(r"\bmodule\.exports\b|\bexports\.\w|^\s*export\s", re.M)
SPECIFIER = re.compile(r"(?:\bfrom\s*|\brequire\s*\(\s*|\bimport\s*\(\s*|^\s*import\s+)(['\"`])([^'\"`]+)\1", re.M)
BUILT_IMPORT = re.compile(r"\b(?:import|require)\s*\(\s*(?:(['\"])([^'\"]*)\1\s*\+|`([^`$]*)\$\{)")
BUILT_KEY = re.compile(r"\[\s*(?:(['\"])([\w$]+)\1\s*\+|`([\w$]+)\$\{)")
ENTRY = re.compile(r"(?:\A|/)(?:index|main|server|app|cli)\.[cm]?[jt]sx?\Z|\.config\.[cm]?[jt]s\Z|\.stories\.|"
                   r"(?:\A|/)(?:bin|scripts|pages|app|routes|public|e2e)/")


def strip_comments(text: str) -> str:
    """The text with // and /* */ comments blanked; strings, regex-free lines and newlines kept."""
    out: list[str] = []
    index, size = 0, len(text)
    while index < size:
        char = text[index]
        if char in "\"'`":
            end = index + 1
            while end < size and text[end] != char and not (char != "`" and text[end] == "\n"):
                end += 2 if text[end] == "\\" else 1
            out.append(text[index:end + 1])
            index = end + 1
        elif text.startswith("//", index) and not text[max(0, index - 1):index] == ":":
            end = text.find("\n", index)
            index = size if end < 0 else end
        elif text.startswith("/*", index):
            end = text.find("*/", index + 2)
            chunk = text[index:size if end < 0 else end + 2]
            out.append("\n" * chunk.count("\n"))
            index = size if end < 0 else end + 2
        else:
            out.append(char)
            index += 1
    return "".join(out)


def _resolve(importer: str, spec: str, paths: set[str]) -> str | None:
    if spec.startswith("."):
        base = posixpath.normpath(posixpath.join(posixpath.dirname(importer), spec))
    elif spec.startswith(("@/", "~/")):
        base = spec[2:]
    else:
        base = spec
    for root in ("", "src/"):
        stem = root + base
        for candidate in [stem] + [stem + ext for ext in JS] + [f"{stem}/index{ext}" for ext in JS]:
            if candidate in paths:
                return candidate
        if Path(stem).suffix in (".js", ".jsx") and Path(stem).with_suffix(".ts").as_posix() in paths:
            return Path(stem).with_suffix(".ts").as_posix()
    return None


def _entries(project: Path, other_text: str) -> str:
    doc = facts.package_json(project) or {}
    keys = [doc.get(k) for k in ("main", "module", "bin", "exports", "scripts", "browser")]
    return other_text + "\n" + repr(keys)


def collect(project: Path, files: list[str], other_text: str) -> tuple[list[dict], list[dict]]:
    raw = {rel: facts.read_text(project / rel) or "" for rel in files if Path(rel).suffix in JS and not rel.startswith(".factory/")}
    texts = {rel: strip_comments(text) for rel, text in raw.items()}
    paths = set(texts)
    imported: set[str] = set()
    dynamic_dirs: list[str] = []
    key_prefixes: set[str] = set()
    for rel, text in texts.items():
        for _quote, spec in SPECIFIER.findall(text):
            target = _resolve(rel, spec, paths)
            if target and target != rel:
                imported.add(target)
        for match in BUILT_IMPORT.finditer(text):
            prefix = match.group(2) if match.group(2) is not None else match.group(3)
            if prefix.startswith("."):
                dynamic_dirs.append(posixpath.normpath(posixpath.join(posixpath.dirname(rel), prefix)).rstrip("/") + "/")
        key_prefixes |= {m.group(2) or m.group(3) for m in BUILT_KEY.finditer(text)}
    counted = {rel: EXPORT_LIST.sub(" ", text) for rel, text in texts.items()}
    joined = "\n".join(counted.values())
    whole = "\n".join(texts.values())
    entries = _entries(project, other_text)
    dead, doubt = [], []
    for rel, text in texts.items():
        in_dynamic = any(rel.startswith(d) or (rel + "/").startswith(d) for d in dynamic_dirs)
        named = re.search(rf"(?<![\w.-]){re.escape(Path(rel).name)}\b|{re.escape(rel)}|{re.escape(str(Path(rel).with_suffix('')))}(?![\w-])", entries)
        is_entry = bool(ENTRY.search(rel) or facts.is_test(rel, project) or named)
        if EXPORTS.search(text) and rel not in imported and not is_entry:
            item = {"path": rel, "line": 1, "rule": "unreferenced_module"}
            if in_dynamic:
                doubt.append({**item, "confidence": "doubt", "summary": f"{rel}: loaded by a built import path"})
            else:
                dead.append({**item, "confidence": "medium", "summary": f"{rel} exports code no file imports"})
        lines = text.splitlines()
        for number, line in enumerate(lines, 1):
            match = DEF.match(line)
            if not match:
                continue
            prefix = match.group(1) or match.group(3) or match.group(5) or ""
            name = match.group(2) or match.group(4) or match.group(6)
            if "default" in prefix and (rel in imported or is_entry):
                continue
            pattern = re.compile(rf"(?<![\w$]){re.escape(name)}(?![\w$])")
            quoted = len(re.findall(rf"[\"'`]{re.escape(name)}[\"'`]", whole))
            uses = len(pattern.findall(joined)) - len(pattern.findall(EXPORT_LIST.sub(" ", line))) \
                - len(re.findall(rf"[\"'`]{re.escape(name)}[\"'`]", joined))
            if uses > 0 or (is_entry and (prefix or re.search(rf"exports\b[^\n]*\b{re.escape(name)}\b", text))):
                continue
            exported = bool(prefix) or bool(re.search(rf"(?:module\.)?exports\b[^\n]*\b{re.escape(name)}\b|export\s*\{{[^}}]*\b{re.escape(name)}\b", text))
            item = {"path": rel, "line": number, "rule": "unreferenced"}
            reason = ("named in a string" if quoted else "a built import path loads its file" if in_dynamic and exported
                      else "a built lookup can reach it" if any(name.startswith(p) for p in key_prefixes) else None)
            if reason:
                doubt.append({**item, "confidence": "doubt", "summary": f"{name}: {reason}"})
            else:
                dead.append({**item, "confidence": "medium" if exported else "high", "summary": f"{name} is never referenced"})
    return dead, doubt
