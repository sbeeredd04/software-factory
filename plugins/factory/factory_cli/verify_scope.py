"""Which tests verify runs by default: the change's own tests plus the tests related to the changed files.

pytest and go test commands run whole only when asked (`factory verify --whole-suite` or
`checks.whole_suite = true`): the whole suite took 47% of factory agent time and gave no
signal in most runs. By default those commands are aimed:

- pytest: the test files related to a changed source file, appended to the command. A test file
  is related when its name is test_<stem>.py or <stem>_test.py, or one of its imports names
  the stem (a package's __init__.py stands for the package name).
- go test: `go test -count=1 ./<dir>` for each package that holds a changed non-test .go file.
- any other runner cannot be aimed at files: its configured command runs as before, and the
  result says the scope fell back to it.

The selection is a name and import heuristic, not a feature map. It is not yet verified as a
regression net; the feature map is the design it stands in for.
"""

from __future__ import annotations

import ast
import re
import shlex
import subprocess
from pathlib import Path, PurePosixPath

from factory_cli import config, facts, failing_units, fair_base, shell
from factory_cli.common import Context, FactoryError

# What names another file in a language that is not Python: a path behind from, import, require or include, as
# '../lib/price-list.js' or <price.h>, and a dotted name behind import or use, as com.shop.Price or crate::price::total
_PATH = re.compile(r"""(?:\bfrom|\bimport|\brequire(?:_relative)?|\binclude)\s*\(?\s*['"<]([^'"<>\n]+)['">]""")
_DOTTED = re.compile(r"^\s*(?:pub\s+|@testable\s+)?(?:import(?:\s+static)?|use)\s+([\w$]+(?:(?:\.|::|\\)[\w$]+)*)"
                     r"(?=\s*(?:;|$|::|\.\*|\s+as\b))", re.MULTILINE)
_MARK = re.compile(r"\Atest[_-]|[_-]?(?:unit)?(?:tests?|spec)\Z", re.IGNORECASE)  # what makes the name of a test out of a source's
_FOLDER = {"__init__", "index", "mod"}  # a file that stands for its folder
_INLINE = "#[cfg(test)]"  # Rust keeps unit tests in the source file, from this line on
# A pytest option that takes no next word, so that a path may follow it: letters whose last is none of -k -m -c -p -o -W -n,
# a long option with its value, and the usual long switches. Behind any other long option a path is taken for its value.
_SWITCH = re.compile(r"-[A-Za-z]*[^kmcpoWn\W]\Z|--[^=]+=|--(?:lf|ff|sw|co|pdb|verbose|quiet|exitfirst|last-failed|failed-first"
                     r"|stepwise|collect-only|strict-markers|strict-config|no-header|no-summary|disable-warnings|cache-clear)\Z")


def commands(ctx: Context, key: str, checks: dict | None = None) -> list[str]:
    """The configured [checks] commands under key, blanks and non-strings dropped. With no test command on record, as in a
    project that began empty, the ones its own files name: a pytest file run as a plain script tests nothing and exits 0."""
    if checks is None:
        checks = config.load(ctx).get("checks", {})
    listed = checks.get(key, []) if isinstance(checks, dict) else []
    found = [cmd for cmd in listed if isinstance(cmd, str) and cmd.strip()] if isinstance(listed, list) else []
    return found or (facts.test_commands(ctx.project) if key == "test" else [])


def whole_suite(ctx: Context, asked: bool, checks: dict | None = None) -> bool:
    """True when the run asked for the whole suite or checks.whole_suite is set."""
    if asked:
        return True
    if checks is None:
        checks = config.load(ctx).get("checks", {})
    value = checks.get("whole_suite", False) if isinstance(checks, dict) else False
    if not isinstance(value, bool):
        raise FactoryError("corrupt_config", "checks.whole_suite must be true or false")
    return value


def pytest_paths(words: list[str], root: Path | None, *, explicit: bool = False) -> list[int]:
    """Positions of path operands in a direct pytest command. For advice, abstain on ambiguous operands."""
    starts = [at for at, word in enumerate(words) if Path(word).name in ("pytest", "py.test")]
    start = starts[-1] + 1
    candidates = [at for at in range(start, len(words)) if not words[at].startswith("-")]
    paths = [at for at in candidates if root and (root / words[at].split("::")[0]).exists()
             and (at == start or not words[at - 1].startswith("-") or _SWITCH.match(words[at - 1]))]
    return [] if explicit and (len(starts) != 1 or paths != candidates) else paths


def outside_targets(root: Path, commands: list[str], paths: set[str]) -> list[str]:
    """Only report a targeted pass outside every explicit project test path. Unknown scope earns no advice."""
    if not paths or not commands:
        return []
    targets = []
    for command in commands:
        words = failing_units.direct_words(command)
        if not words or shell.command_words(words) != words:  # A wrapper can change the working directory.
            return []
        if failing_units.runner_argv(words) == "pytest":
            named = [words[i].split("::")[0] for i in pytest_paths(words, root, explicit=True)]
        elif facts.invokes_unittest(command):
            options, args = facts.unittest_selection(words)
            if args[:1] != ["discover"] or len(args) > (1 if "start" in options else 2):
                return []
            named = [options.get("start") or (args[1] if len(args) > 1 else "")]
        else:
            return []
        if not named or not all(named):
            return []
        targets.extend(root / name for name in named)
    try:
        roots = {target.resolve(strict=True) for target in targets}
        resolved = ((p, (root / p).resolve(strict=True)) for p in paths)
        return sorted(p for p, file in resolved if not any(file.is_relative_to(target) for target in roots))
    except (OSError, RuntimeError):
        return []


def aim(command: str, files: list[str], root: Path | None = None) -> str:
    """A pytest command aimed at these test files, which stand in place of the paths it names: behind `pytest -q tests` a
    file would run with the whole folder. A command that does more than call pytest, such as `cd app && pytest`, cannot
    be aimed and comes back as it is, to run whole."""
    if not files or failing_units.runner(command) != "pytest":
        return command
    words = shlex.split(command)
    paths = pytest_paths(words, root)
    kept = shlex.join(word for at, word in enumerate(words) if at not in paths) if paths else command
    return f"{kept} {shlex.join(files)}"


def sources(project: Path, base_sha: str) -> list[str]:
    """The change's files that are not tests, fixtures or helpers, .factory/ left out."""
    return [path for path in fair_base.changed_paths(project, base_sha) if not fair_base.testish(path, project)]


def _stems(paths: list[str]) -> set[str]:
    stems = set()
    for path in paths:
        pure = PurePosixPath(path)
        if pure.suffix != ".py":
            continue
        stem = pure.parent.name if pure.stem == "__init__" else pure.stem
        if stem:
            stems.add(stem)
    return stems


def _test_stem(name: str) -> str:
    stem = name[:-3]
    return stem[5:] if stem.startswith("test_") else stem[:-5] if stem.endswith("_test") else stem


def _python_imports(text: str) -> list[tuple[list[str], bool]]:
    try:
        nodes = list(ast.walk(ast.parse(text)))
    except (SyntaxError, ValueError):
        return []
    found = [(alias.name.split("."), False) for node in nodes if isinstance(node, ast.Import) for alias in node.names]
    return found + [([*(node.module or "").split("."), alias.name], True) for node in nodes if isinstance(node, ast.ImportFrom)
                    for alias in node.names]


def _imports(path: Path, wanted: set[str]) -> list[tuple[list[str], bool]]:
    """What a file imports. A file whose text holds none of the wanted names, in any case of letters, imports none of them and
    is not parsed: that took seconds at every verify of a repository with thousands of tests."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return []
    low = text.lower()
    return imports(text, path.suffix == ".py") if any(name.lower() in low for name in wanted) else []


def imports(text: str, python: bool) -> list[tuple[list[str], bool]]:
    """What a file's text imports, each as (the names on the way, whether the last may be a name inside the module): shop.price as
    [shop, price], '../lib/price-list.js' as [lib, price-list]. Python is read as Python, so an import over several lines counts."""
    if python:
        return _python_imports(text)
    paths = [([part.split(".")[0] for part in re.split(r"[/\\]", spec)], False) for spec in _PATH.findall(text)]
    return paths + [(re.split(r"\.|::|\\", spec), True) for spec in _DOTTED.findall(text)]


def _stands_for(path: str) -> str:
    """The name an import of this file ends at: its own less the endings, or its folder's when it is the folder's own index,
    mod or __init__."""
    where = PurePosixPath(path)
    name = where.name.split(".")[0]
    return (where.parent.name if name in _FOLDER else name).lower()


def _ends(path: Path, known: set[str], wanted: set[str]) -> set[str]:
    """The names the imports of a file end at. index, mod and __init__ stand for the folder before them; and where the last
    name may lie inside a module (from shop import total) and no file is called so, the import ends one before it."""
    found = set()
    for names, inner in _imports(path, wanted):
        names = [name.lower() for name in names if name not in ("", ".", "..")]
        while len(names) > 1 and names[-1] in _FOLDER:
            names.pop()
        if inner and len(names) > 1 and names[-1] not in known:
            names.pop()
        found.update(names[-1:])
    return found


def python_related(project: Path, files: list[str], stems: set[str], exclude: set[str]) -> list[str]:
    """Test files whose name or imports name one of the stems, anywhere on the way: more than tied_tests takes, since a test
    run too many costs time and a test not run costs a regression."""
    found = []
    for path in files:
        if path in exclude or path.startswith(".factory/") or not (path.endswith(".py") and facts.is_test(path, project)):
            continue
        if _test_stem(PurePosixPath(path).name) in stems or stems & {name for names, _ in _imports(project / path, stems) for name in names}:
            found.append(path)
    return found


def tied_tests(project: Path, code: list[str]) -> list[str]:
    """The test files, of any language, that a name or an import ties to these changed code files: test_price.py, price.test.js
    or PriceTest.java to price.*, a file with an import that ends at one of them (_ends), and a Go test to the package it
    lies in. A test that imports another file of the folder is not tied to the folder's index."""
    listed = _listed(project)
    stems = {_stands_for(path) for path in code} - {""}
    known = {_stands_for(path) for path in listed if PurePosixPath(path).suffix.lower() in facts.CODE}
    packages = {PurePosixPath(path).parent for path in code if path.endswith(".go")}
    found = []
    for path in listed:
        where = PurePosixPath(path)
        if path.startswith(".factory/") or not facts.is_test(path, project):
            continue
        if (_MARK.sub("", where.name.split(".")[0]).lower() in stems or path.endswith(".go") and where.parent in packages
                or _ends(project / path, known, stems) & stems):
            found.append(path)
    return found


def inline_tests(project: Path, path: str, sha: str) -> bool | None:
    """Whether the tests a code file holds itself (Rust, from #[cfg(test)] on) are to the letter what they were at sha: only
    then do they say that the code does what it did. None when it holds none."""
    now = facts.read_text(project / path) or ""
    if _INLINE not in now:
        return None
    shown = subprocess.run(["git", "-C", str(project), "show", f"{sha}:./{path}"], capture_output=True, check=False)
    before = shown.stdout.decode("utf-8", "replace") if shown.returncode == 0 else ""
    return _INLINE in before and now[now.index(_INLINE):] == before[before.index(_INLINE):]


def go_packages(paths: list[str]) -> list[str]:
    """./<dir> for every directory with a changed non-test .go file."""
    dirs = {PurePosixPath(path).parent.as_posix() for path in paths if path.endswith(".go") and not path.endswith("_test.go")}
    return sorted("./" if folder == "." else f"./{folder}" for folder in dirs)


def _listed(project: Path) -> list[str]:
    out = fair_base._git(project, "ls-files", "--cached", "--others", "--exclude-standard", "-z")
    return sorted(path for path in str(out).split("\0") if path)


def aimed(commands: list[str], project: Path, base_sha: str, change_tests: list[str]) -> tuple[list[str], list[str]]:
    """(commands to run, configured commands that cannot be aimed). Empty commands: nothing is related."""
    # Opaque commands may include another required check, even when no related file remains.
    targets = ["go" if facts.go_test(cmd) else failing_units.runner(cmd) if facts.names_pytest(cmd) else None
               for cmd in commands]
    if not any(targets):
        return [], commands.copy()
    changed = sources(project, base_sha)
    stems = _stems(changed)
    py_files: list[str] | None = None
    planned: list[str] = []
    unaimed: list[str] = []
    for command, kind in zip(commands, targets):
        if kind == "pytest":
            if py_files is None:
                py_files = python_related(project, _listed(project), stems, set(change_tests)) if stems else []
            if py_files:
                run = aim(command, py_files, project)
                (unaimed if run == command else planned).append(run)
        elif kind == "go":
            planned.extend(
                f"go test -count=1 {package}" for package in go_packages(changed) if (project / package).is_dir()
            )
        else:
            unaimed.append(command)
    return list(dict.fromkeys(planned)), unaimed
