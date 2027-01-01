"""Repo facts read from files alone: languages, which file is a test, package managers, candidate commands, CI steps.

Nothing here runs a project command or writes a file. `factory diagnose`, `factory profile prove`
and the setup audit share it. A candidate is a command the repo's own files name, with the
`file:line` it came from and the files it reads (its inputs, hashed by the recipe).
"""

from __future__ import annotations

import fnmatch
import hashlib
import json
import re
import shlex
import subprocess
import tomllib
from pathlib import Path, PurePosixPath

LANGUAGES = {
    ".py": "python", ".js": "javascript", ".mjs": "javascript", ".cjs": "javascript", ".jsx": "javascript",
    ".ts": "typescript", ".tsx": "typescript", ".go": "go", ".rs": "rust", ".rb": "ruby", ".java": "java",
    ".kt": "kotlin", ".sh": "shell", ".c": "c", ".h": "c", ".cpp": "cpp", ".cs": "csharp", ".php": "php",
    ".swift": "swift",
}
CODE = {  # what holds code or a prompt; anything else is data or text
    *LANGUAGES, ".vue", ".svelte", ".astro", ".dart", ".scala", ".ex", ".exs", ".lua", ".pl", ".r", ".sql", ".cc",
    ".cxx", ".hpp", ".hh", ".m", ".mm", ".mts", ".cts", ".bash", ".bats", ".zsh", ".ps1", ".j2", ".jinja", ".prompt",
}
LOCKFILES = {
    "package-lock.json": "npm", "yarn.lock": "yarn", "pnpm-lock.yaml": "pnpm", "bun.lockb": "bun",
    "poetry.lock": "poetry", "uv.lock": "uv", "Pipfile.lock": "pipenv", "requirements.txt": "pip",
    "go.mod": "go", "Cargo.toml": "cargo", "Gemfile.lock": "bundler", "composer.lock": "composer",
}
SKIP_DIRS = {".git", "node_modules", ".venv", "venv", "__pycache__", ".factory", "dist", "build", ".tox"}
PY_CONFIGS = ("pytest.ini", "pyproject.toml", "setup.cfg", "tox.ini", "conftest.py")
PY_DEPS = ("requirements.txt", "requirements-dev.txt", "poetry.lock", "uv.lock", "Pipfile.lock")
NODE_LOCKS = ("package-lock.json", "yarn.lock", "pnpm-lock.yaml")
NPM_DEFAULT_TEST = "no test specified"
_SHELL_META = re.compile(r"[;&|<>`$()\n]")
_JS = (".js", ".mjs", ".cjs", ".jsx", ".ts", ".tsx", ".mts", ".cts")
_TEST_FOLDERS = ("test", "tests", "__tests__")
# What the usual runners of a language collect by default: its suffixes, the names, less the suffix and with the letters as
# written, that make a file a test wherever it lies, and the folders where its tests are kept besides _TEST_FOLDERS.
_COLLECTED = (
    ((".py",), ("test_*", "*_test", "test", "tests"), ()),  # pytest; unittest and Django take tests.py too
    ((".go",), ("*_test",), ()),  # go test
    (_JS, ("*.test", "*.spec", "*.cy"), ("spec", "specs")),  # jest, vitest, node --test, mocha, Jasmine, Cypress
    ((".rb",), ("*_spec", "*_test"), ("spec", "specs")),  # RSpec, minitest
    ((".java", ".kt", ".cs", ".php", ".swift"), ("?*Test", "?*Tests"), ()),  # JUnit, NUnit, xUnit, PHPUnit, XCTest
    ((".rs",), ("tests",), ()),  # cargo: the mod tests of a module, in a file of its own
    ((".bats",), ("*",), ()),
)
# What only sounds like a test and is product as often: job_spec.py, ab-test.js, JobSpec, HotelSuite, TestFlightClient, and
# the folders src/ab-test, load_test, SpeedTest, spec or app/testing. It counts with a second witness: a name of this kind in
# a test folder, or a file that says itself that it is a test (_SAYS_SO).
_SOUNDS = re.compile(r"(?:tests?|test[_-].+|Test[A-Z].*|.+[._-](?:unit)?tests?|.+(?:Tests?|TestCase|Spec|Suite|spec))\Z")
_SOUNDS_FOLDER = re.compile(r"(?:(?:.*[._-])?(?:tests?|specs?|testing)|.*(?:Tests?|Specs?))\Z")
_SAYS_SO = re.compile(  # a test framework that the file names, or the calls that hold a test in JavaScript
    r"\b(?:org\.junit|junit\.framework|org\.testng|kotlin\.test|io\.kotest|org\.scalatest|org\.specs2|spock\.lang|Xunit"
    r"|NUnit\.Framework|VisualStudio\.TestTools|PHPUnit|PhpSpec|XCTest|pytest|unittest|node:test|jest|vitest|mocha|R[Ss]pec"
    r"|[Mm]initest)\b|@Test\b|^import Testing\b|^\s*(?:describe|it|test)\(\s*['\"`]", re.M)
_PY_FUNCTION = re.compile(r"^(?:async\s+)?def test", re.M)  # a test outside a class: pytest runs it, unittest does not
_PY_COLLECTED = re.compile(r"^\s*(?:async\s+)?def test|^class Test|\bTestCase\b", re.M)  # what pytest or unittest would run
RECOGNISED = re.compile(
    r"\A(?:python3? (?:-[BEIsSu]+ |-[WX] \S+ )*-m (?:pytest|unittest)|pytest|npm (?:test|run [\w:.-]+)|yarn [\w:.-]+|pnpm (?:run )?[\w:.-]+"
    r"|go (?:test|vet)|cargo (?:test|clippy)|make [\w.-]+|ruff check|flake8|mypy|npx (?:eslint|jest|vitest)"
    r"|eslint|node --test)(?:\s|\Z)"
)


def git_files(root: Path) -> list[str]:
    """Tracked and untracked, not ignored, files; a walk that skips dependency dirs without git."""
    try:
        out = subprocess.run(
            ["git", "-C", str(root), "ls-files", "-z", "--cached", "--others", "--exclude-standard"],
            capture_output=True, check=True,
        ).stdout.decode("utf-8", "replace")
        return sorted(name for name in out.split("\0") if name and (root / name).is_file())
    except (OSError, subprocess.CalledProcessError):
        found = []
        for path in root.rglob("*"):
            rel = path.relative_to(root)
            if path.is_file() and not SKIP_DIRS.intersection(rel.parts):
                found.append(rel.as_posix())
        return sorted(found)


def _row(suffix: str) -> tuple[tuple[str, ...], tuple[str, ...]]:
    """(the names, the folders besides _TEST_FOLDERS) of the language that has this suffix."""
    return next((row[1:] for row in _COLLECTED if suffix in row[0]), ((), ()))


def _says_so(path: str, root: Path | None) -> bool:
    """The second witness: the file itself, read under root, says that it is a test. Without root nothing says so."""
    return root is not None and bool(_SAYS_SO.search(read_text(root / path) or ""))


def sounds(path: str) -> bool:
    """Whether the file's name or a folder on the way to it only sounds like a test's, so that what the file says decides."""
    where = PurePosixPath(path)
    return bool(_SOUNDS.match(where.stem)) or any(_SOUNDS_FOLDER.match(part) for part in where.parts[:-1])


def _in_folder(path: str, root: Path | None, sure: tuple[str, ...]) -> bool:
    """Whether a folder on the way to the file is called as one of sure, or only sounds like a test folder while the file
    itself is the second witness."""
    folders = PurePosixPath(path).parts[:-1]
    return any(part.lower() in sure for part in folders) or any(_SOUNDS_FOLDER.match(part) for part in folders) and _says_so(path, root)


def test_folder(path: str, root: Path | None = None) -> bool:
    """Whether the file lies in a folder that holds tests: test, tests or __tests__, spec/ for Ruby and JavaScript, or a
    folder that only sounds like one (unit_tests, Shop.Tests, src/ab-test, testing) when the file says itself that it is
    a test. root is where the file can be read; without it such a folder does not count."""
    return _in_folder(path, root, _TEST_FOLDERS + _row(PurePosixPath(path).suffix.lower())[1])


def named_test(path: str, root: Path | None = None) -> bool:
    """Whether the file's own name makes it a test: one that a runner of its language collects by default (_COLLECTED), or
    one that only sounds like it (_SOUNDS) with a second witness, a test folder or what the file says itself."""
    where = PurePosixPath(path)
    stem, suffix = where.stem, where.suffix.lower()
    if any(fnmatch.fnmatchcase(stem, name) for name in _row(suffix)[0]):
        return True
    return suffix in CODE and bool(_SOUNDS.match(stem)) and (test_folder(path, root) or _says_so(path, root))


def is_test(path: str, root: Path | None = None) -> bool:
    """Whether a test runner collects this file: the one answer for everything that asks. Its name says so, or it is code in a
    test folder, where node --test, cargo and their kin take every file; Python and Go go by the name alone. In doubt it is
    product code: then the base side takes its change away, and a right test is still red there.
    fair_base.testish also counts the fixtures and helpers of the tests."""
    suffix = PurePosixPath(path).suffix.lower()
    return named_test(path, root) or suffix in CODE - {".py", ".go"} and _in_folder(path, root, _TEST_FOLDERS)


def read_text(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return None


def sha256(path: Path) -> str:
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return "absent"


def line_of(text: str, needle: str) -> int:
    for number, line in enumerate(text.splitlines(), 1):
        if needle in line:
            return number
    return 1


def languages(files: list[str]) -> dict[str, int]:
    counts: dict[str, int] = {}
    for name in files:
        lang = LANGUAGES.get(Path(name).suffix.lower())
        if lang:
            counts[lang] = counts.get(lang, 0) + 1
    return dict(sorted(counts.items(), key=lambda item: (-item[1], item[0])))


MANIFESTS = {"package.json": "npm", "pyproject.toml": "pip", "setup.py": "pip"}


def package_managers(files: list[str]) -> list[dict]:
    """Root lock files; a root manifest with no lock file of its ecosystem names the default manager."""
    found = [{"manager": LOCKFILES[name], "file": name, "lockfile": True} for name in files if name in LOCKFILES]
    node = {"npm", "yarn", "pnpm", "bun"}
    python = {"poetry", "uv", "pipenv", "pip"}
    have = {item["manager"] for item in found}
    for name, manager in MANIFESTS.items():
        family = node if manager == "npm" else python
        if name in files and not have & family:
            found.append({"manager": manager, "file": name, "lockfile": False})
            have.add(manager)
    return found


def _candidate(kind: str, command: str, runner: str, source: str, inputs: list[str]) -> dict:
    return {"kind": kind, "command": command, "runner": runner, "source": source, "inputs": sorted(set(inputs))}


def _node_runner(script: str) -> str:
    for word, runner in (("node --test", "node-test"), ("jest", "jest"), ("vitest", "vitest"), ("mocha", "mocha"),
                         ("eslint", "eslint")):
        if word in script:
            return runner
    return "npm-script"


def package_json(root: Path) -> dict | None:
    return _package(read_text(root / "package.json"))


def _package(text: str | None) -> dict | None:
    try:
        doc = json.loads(text or "")
    except json.JSONDecodeError:
        return None
    return doc if isinstance(doc, dict) else None


def _has_test_script(doc: dict | None) -> bool:
    """Whether a package.json names a test script that runs something: npm's placeholder does not."""
    scripts = (doc or {}).get("scripts")
    script = scripts.get("test") if isinstance(scripts, dict) else None
    return isinstance(script, str) and NPM_DEFAULT_TEST not in script


def first_test_script(root: Path, path: str, rev: str) -> bool:
    """Whether path is a package.json whose test script comes with the change: at rev it names none, or npm's placeholder.
    Such a file stays on the base side as the change has it (fair_base.plan). Put back, `npm test` runs no test there at
    all and is red whatever the tests hold, so a test with an empty body would count as failing without the change."""
    if PurePosixPath(path).name != "package.json" or not _has_test_script(_package(read_text(root / path))):
        return False
    shown = subprocess.run(["git", "-C", str(root), "show", f"{rev}:./{path}"], capture_output=True, check=False)
    return not _has_test_script(_package(shown.stdout.decode("utf-8", "replace") if shown.returncode == 0 else None))


def _node(root: Path, files: list[str]) -> list[dict]:
    doc = package_json(root)
    if doc is None:
        return []
    text = read_text(root / "package.json") or ""
    scripts = doc.get("scripts") if isinstance(doc.get("scripts"), dict) else {}
    tool = "yarn" if "yarn.lock" in files else "pnpm" if "pnpm-lock.yaml" in files else "npm"
    inputs = ["package.json", *[name for name in NODE_LOCKS if name in files]]
    found = []
    for key, kind in (("test", "test"), ("lint", "lint")):
        script = scripts.get(key)
        if not isinstance(script, str):
            continue
        command = f"{tool} test" if key == "test" else f"{tool} run lint"
        needle = '"' + key + '"'
        found.append(_candidate(kind, command, _node_runner(script), f"package.json:{line_of(text, needle)}", inputs))
    return found


def _node_tests(root: Path, files: list[str]) -> list[dict]:
    """Node's own runner, for tests written for it in a project whose package.json names no test script."""
    if _has_test_script(package_json(root)):
        return []
    tests = [name for name in files if re.search(r"\.test\.[cm]?js\Z|(?:\A|/)test/[^/]+\.[cm]?js\Z", name)
             and "node:test" in (read_text(root / name) or "")]
    return [_candidate("test", "node --test", "node-test", f"{tests[0]}:1", [])] if tests else []


def _pytest_source(root: Path, files: list[str]) -> str | None:
    for name, marker in (("pytest.ini", "[pytest]"), ("pyproject.toml", "[tool.pytest"),
                         ("setup.cfg", "[tool:pytest]"), ("tox.ini", "[pytest]")):
        text = read_text(root / name) if name in files else None
        if text and marker in text:
            return f"{name}:{line_of(text, marker)}"
    if "conftest.py" in files or any(name.endswith("/conftest.py") for name in files):
        return "conftest.py:1" if "conftest.py" in files else f"{next(n for n in files if n.endswith('/conftest.py'))}:1"
    return None


def _python_test_candidates(root: Path, files: list[str], *, require_collected: bool) -> list[dict]:
    """Diagnose can suggest pytest from configuration or a filename alone. Automatic checks need a collected test.
    One test outside unittest settles the runner. Choosing unittest requires every file and every naming pattern."""
    inputs = [name for name in (*PY_CONFIGS, *PY_DEPS) if name in files]

    def pytest(source: str) -> list[dict]:
        return [_candidate("test", "python3 -m pytest -q", "pytest", source, inputs)]

    source = None if require_collected else _pytest_source(root, files)
    if source:
        return pytest(source)
    tests = []
    collected = False
    for name in files:
        if not name.endswith(".py") or not is_test(name):
            continue
        tests.append(name)
        text = read_text(root / name) or ""
        if not _PY_COLLECTED.search(text):
            continue
        if require_collected and not collected:
            source = _pytest_source(root, files)
        collected = True
        if source or "unittest" not in text or "pytest" in text or _PY_FUNCTION.search(text):
            return pytest(source or f"{tests[0]}:1")
    if not collected:
        return pytest(f"{tests[0]}:1") if tests and not require_collected else []
    return _unittest_candidates(files, tests, inputs)


def _unittest_candidates(files: list[str], tests: list[str], inputs: list[str]) -> list[dict]:
    """Discovery descends through packages only. Preserve package imports and run each root and pattern once."""
    packages = {PurePosixPath(f).parent for f in files if f.endswith("/__init__.py")}
    # Keep the old tests/ import root. A second discovery from . must not re-import it as a package.
    legacy = PurePosixPath("tests")
    overlap = legacy in packages and any(f.startswith("tests/") for f in tests)
    packages.discard(legacy)
    direct = []
    found = {}
    for name in tests:
        path = PurePosixPath(name)
        start = path.parent
        while start.name and start in packages:
            start = start.parent
        if overlap and not start.name:
            direct.append(name)
            continue
        folder = str(start)
        if folder.startswith("-"):
            folder = "./" + folder
        pattern = ""
        if not path.name.startswith("test"):
            suffix = re.search(r"[._-][^._-]+[.]py$", path.name)
            pattern = " -p " + shlex.quote("*" + suffix[0] if suffix else path.name)
        command = f"python3 -m unittest discover -s {shlex.quote(folder)}{pattern}"
        if command not in found:
            found[command] = _candidate("test", command, "unittest", f"{name}:1", inputs)
    if direct:
        paths = shlex.join("./" + name if name.startswith("-") else name for name in direct)
        command = f"python3 -m unittest {paths}"
        found[command] = _candidate("test", command, "unittest", f"{direct[0]}:1", inputs)
    return list(found.values())


_UNITTEST_VALUES = {"-s": "start", "--start-directory": "start", "-p": "pattern", "--pattern": "pattern",
                    "-t": "top", "--top-level-directory": "top", "-k": "", "--durations": ""}


def unittest_selection(tokens: list[str]) -> tuple[dict[str, str], list[str]]:
    """Split discovery options from positional paths and named tests."""
    words = iter(tokens[tokens.index("unittest") + 1:] if "unittest" in tokens else [])
    said: dict[str, str] = {}
    named = []
    for word in words:
        name, equals, value = word.partition("=")
        if name in _UNITTEST_VALUES:
            said[_UNITTEST_VALUES[name]] = value if equals else next(words, "")
        elif not word.startswith("-"):
            named.append(word)
    return said, named


def discovers(command: str, path: str, root: Path) -> bool:
    """Whether a unittest command loads this test file. Discovery takes the names that fit its pattern below its start folder and
    goes down only into packages, so a test beside the code, or in a folder without __init__.py, never runs. A command that
    names its tests loads what it names."""
    try:
        words = shlex.split(command)
    except ValueError:
        return True  # nothing can be read from it, so nothing says the file is left out
    said, named = unittest_selection(words)
    if named and named[0] != "discover":
        return path in named
    start, pattern = [*named[1:3], "", ""][:2]
    try:
        below = PurePosixPath(path).relative_to(PurePosixPath(said.get("start") or start or "."))
    except ValueError:
        return False
    folders = [root / path[:len(path) - len(below.as_posix())] / folder for folder in list(below.parents)[:-1]]
    fits = below.stem.isidentifier() and fnmatch.fnmatchcase(below.name, said.get("pattern") or pattern or "test*.py")
    return fits and all((folder / "__init__.py").is_file() for folder in folders)


def _python(root: Path, files: list[str]) -> list[dict]:
    if not any(name.endswith(".py") for name in files):
        return []
    found = _python_test_candidates(root, files, require_collected=False)
    pyproject = read_text(root / "pyproject.toml") if "pyproject.toml" in files else None
    for name in ("ruff.toml", ".ruff.toml"):
        if name in files:
            found.append(_candidate("lint", "ruff check .", "ruff", f"{name}:1", [name]))
            break
    else:
        if pyproject and "[tool.ruff" in pyproject:
            found.append(_candidate("lint", "ruff check .", "ruff", f"pyproject.toml:{line_of(pyproject, '[tool.ruff')}",
                                    ["pyproject.toml"]))
    if ".flake8" in files:
        found.append(_candidate("lint", "flake8", "flake8", ".flake8:1", [".flake8"]))
    return found


def _other(root: Path, files: list[str]) -> list[dict]:
    found = []
    if "go.mod" in files:
        found.append(_candidate("test", "go test ./...", "go", "go.mod:1", [n for n in ("go.mod", "go.sum") if n in files]))
    if "Cargo.toml" in files:
        found.append(_candidate("test", "cargo test", "cargo", "Cargo.toml:1",
                                [n for n in ("Cargo.toml", "Cargo.lock") if n in files]))
    text = read_text(root / "Makefile") if "Makefile" in files else None
    for target in ("test", "lint"):
        if text and re.search(rf"^{target}\s*:", text, re.M):
            line = next(i for i, l in enumerate(text.splitlines(), 1) if re.match(rf"{target}\s*:", l))
            found.append(_candidate(target, f"make {target}", "make", f"Makefile:{line}", ["Makefile"]))
    return found


def ci_steps(root: Path, files: list[str]) -> list[dict]:
    """Every `run:` command in GitHub workflow files, one line each, with file:line."""
    steps = []
    for name in files:
        if not re.match(r"\A\.github/workflows/[^/]+\.ya?ml\Z", name):
            continue
        lines = (read_text(root / name) or "").splitlines()
        index = 0
        while index < len(lines):
            match = re.match(r"\A(\s*)(?:-\s+)?run:\s*(.*)\Z", lines[index])
            index += 1
            if not match:
                continue
            value = match.group(2).strip()
            if value and value[0] not in "|>":
                steps.append({"file": name, "line": index, "command": value.strip("'\"")})
                continue
            indent = len(match.group(1))
            while index < len(lines) and (not lines[index].strip() or len(lines[index]) - len(lines[index].lstrip()) > indent):
                if lines[index].strip():
                    steps.append({"file": name, "line": index + 1, "command": lines[index].strip()})
                index += 1
    return steps


def recognised(command: str) -> bool:
    """A single test or lint runner invocation with no shell syntax: safe to offer for a prove."""
    return bool(RECOGNISED.match(command)) and not _SHELL_META.search(command)


def _ci_candidates(steps: list[dict], have: set[str]) -> list[dict]:
    found = []
    for step in steps:
        command = step["command"]
        if command in have or not recognised(command):
            continue
        kind = "lint" if re.search(r"lint|ruff|flake8|eslint|mypy|vet|clippy", command) else "test"
        if kind == "test" and not re.search(r"test|pytest|jest|vitest|unittest", command):
            continue
        have.add(command)
        found.append(_candidate(kind, command, runner_of(command), f"{step['file']}:{step['line']}", [step["file"]]))
    return found


def candidates(root: Path, files: list[str] | None = None) -> list[dict]:
    files = git_files(root) if files is None else files
    found = [*_python(root, files), *_node(root, files), *_node_tests(root, files), *_other(root, files)]
    have = {item["command"] for item in found}
    return found + _ci_candidates(ci_steps(root, files), have)


def test_commands(root: Path) -> list[str]:
    """What runs the project's tests by its own files, when no command is on record. A make target or a CI step may do more
    than test, npm's placeholder script does nothing, and a Python file of bare asserts is a script: none of them counts."""
    files = git_files(root)
    found = [*_python_test_candidates(root, files, require_collected=True),
             *(_node(root, files) if _has_test_script(package_json(root)) else []),
             *_node_tests(root, files), *_other(root, files)]
    return [item["command"] for item in found if item["kind"] == "test" and item["runner"] != "make"]


def invokes_unittest(command: str) -> bool:
    return bool(re.match(r"(?:\S*/)?python[0-9.]*(?: -[BEIsSu]+)* -m unittest(?: |$)", command))


def names_pytest(command: str) -> bool:
    """A unittest discovery directory may itself be named pytest."""
    return "pytest" in command and not invokes_unittest(command)


def runner_of(command: str, root: Path | None = None) -> str:
    """The test runner a command invokes, as far as the words tell; npm scripts read package.json."""
    try:
        words = shlex.split(command)
    except ValueError:
        return "unknown"
    text = " ".join(words)
    if invokes_unittest(text):
        return "unittest"
    if re.search(r"(?:\A|\s|/)(?:pytest|py\.test)(?:\s|\Z)", text) or "-m pytest" in text:
        return "pytest"
    if "-m unittest" in text:
        return "unittest"
    if text.startswith("go test"):
        return "go"
    if text.startswith("cargo test"):
        return "cargo"
    if text.startswith("node --test"):
        return "node-test"
    for word in ("jest", "vitest", "mocha", "eslint", "ruff", "flake8"):
        if re.search(rf"(?:\A|\s|/){word}(?:\s|\Z)", text):
            return word
    script = _npm_script(command, root)
    return _node_runner(script) if script is not None else "unknown"


def _npm_script(command: str, root: Path | None) -> str | None:
    """The package.json script that an npm, yarn or pnpm command runs; None for any other command, or when it names none."""
    words = command.split()
    if root is None or not words or words[0] not in ("npm", "yarn", "pnpm"):
        return None
    doc = package_json(root) or {}
    scripts = doc.get("scripts") if isinstance(doc.get("scripts"), dict) else {}
    script = scripts.get(words[1] if len(words) > 1 and words[1] != "run" else (words[2] if len(words) > 2 else ""))
    return script if isinstance(script, str) else None


_JS_SUFFIXES = {suffix for suffix, language in LANGUAGES.items() if language in ("javascript", "typescript")} | {".mts", ".cts"}
_TAKES = {"pytest": {".py"}, "unittest": {".py"}, "go": {".go"}, "cargo": {".rs"},
          **dict.fromkeys(("node-test", "jest", "vitest", "mocha"), _JS_SUFFIXES)}
_CHAIN = re.compile(r"&&|\|\||[;|]|(?<![<>])&(?!>)")  # what puts a second command behind the first; 2>&1 does not
_CD = re.compile(r"\A\s*cd\s+\S+\s*&&\s*")  # a folder first is still one runner


def go_test(command: str) -> bool:
    """A single Go check can redirect output or compute its package list."""
    return bool(re.match(r"go test(?:\s|$)", command)) and "\n" not in command and not _CHAIN.search(command)


def takes(command: str, path: str, root: Path | None = None) -> bool:
    """Whether the runner of a test command takes test files of this language: node --test loads no .py file, so its green
    run says nothing of one. A command that may run anything stands for every file: one whose words do not name its runner,
    as make or a script, and one that calls more than its runner, as `jest && sh test/run.sh`, itself or in its npm script."""
    command = _CD.sub("", command)
    if _CHAIN.search(command) or _CHAIN.search(_npm_script(command, root) or ""):
        return True
    suffixes = _TAKES.get(runner_of(command, root))
    return suffixes is None or PurePosixPath(path).suffix.lower() in suffixes


def inputs_for(root: Path, command: str, files: list[str] | None = None) -> list[str]:
    """The files a command reads by its runner: configs, manifests and lockfiles, plus paths it names."""
    files = git_files(root) if files is None else files
    runner = runner_of(command, root)
    names: list[str] = []
    if runner in ("pytest", "unittest"):
        names += [n for n in (*PY_CONFIGS, *PY_DEPS) if n in files]
    if runner in ("node-test", "jest", "vitest", "mocha", "eslint", "npm-script") or command.split()[:1] in (["npm"], ["yarn"], ["pnpm"]):
        names += ["package.json", *[n for n in NODE_LOCKS if n in files]]
    if runner == "go":
        names += [n for n in ("go.mod", "go.sum") if n in files]
    if runner == "cargo":
        names += [n for n in ("Cargo.toml", "Cargo.lock") if n in files]
    if runner == "ruff":
        names += [n for n in ("ruff.toml", ".ruff.toml", "pyproject.toml") if n in files]
    if command.startswith("make "):
        names.append("Makefile")
    try:
        words = shlex.split(command)
    except ValueError:
        words = []
    names += [w for w in words[1:] if not w.startswith("-") and (root / w).is_file()]
    return sorted(set(names))


def committed_sha256(root: Path, rel: str, rev: str = "HEAD") -> str:
    """sha256 of the file as committed at rev; "absent" when rev does not hold it."""
    proc = subprocess.run(["git", "-C", str(root), "show", f"{rev}:./{rel}"], capture_output=True, check=False)
    return hashlib.sha256(proc.stdout).hexdigest() if proc.returncode == 0 else "absent"


def hashes(root: Path, paths: list[str], committed: bool = False) -> list[dict]:
    """Working-tree hashes, or with committed=True the hashes at HEAD (what a scratch worktree runs)."""
    digest = (lambda p: committed_sha256(root, p)) if committed else (lambda p: sha256(root / p))
    return [{"path": path, "sha256": digest(path)} for path in sorted(set(paths))]


def changed(root: Path, recorded: list[dict], committed: bool = False) -> list[str]:
    now_ = {item["path"]: item["sha256"] for item in hashes(root, [i["path"] for i in recorded], committed)}
    return [item["path"] for item in recorded if now_.get(item["path"]) != item.get("sha256")]


def read_toml(path: Path) -> dict | None:
    try:
        with path.open("rb") as handle:
            return tomllib.load(handle)
    except (OSError, tomllib.TOMLDecodeError):
        return None
