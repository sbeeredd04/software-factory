"""New code that git ignores is work that no commit holds (pending director sign-off).

`git add .` passes over a file that an ignore rule names, without a word. A change that imports such a file passes every
check in the tree, where the file is, and the branch that the report names does not even load. So seal and land ask one
question (refuse): which files does the run's own change newly import that git ignores and no commit has?

An import is looked up from the folder of the file that makes it and from every folder above it in the project, by its
names (verify_scope.imports). It ends at an ignored file only where no file that git has stands under the same name: a
dependency that is installed and build output beside its source are not found this way. An import that the text had
before the change is no finding either. Generated code is the right work that meets this rule. It passes once a line of the
run's assumptions names the file, or a folder it lies in, as generated or left out, and the director reads that line.
"""

from __future__ import annotations

import re
import subprocess
from pathlib import Path, PurePosixPath

from factory_cli import assume, facts, fair_base, unmerged, verify_scope
from factory_cli.common import Context, FactoryError

SHOWN = 3
_LEFT_OUT = re.compile(r"\bgenerated\b|\bleft out\b", re.IGNORECASE)


def _code(path: str) -> bool:
    return PurePosixPath(path).suffix.lower() in facts.CODE


def _before(project: Path, start: str, path: str) -> str:
    shown = subprocess.run(["git", "-C", str(project), "show", f"{start}:./{path}"], capture_output=True, check=False)
    return shown.stdout.decode("utf-8", "replace") if shown.returncode == 0 else ""


def _new_imports(project: Path, start: str, path: str) -> list[tuple[list[str], bool]]:
    """The imports of a changed file that its text at start did not have."""
    python, now = path.endswith(".py"), facts.read_text(project / path) or ""
    had = verify_scope.imports(_before(project, start, path), python)
    return [found for found in verify_scope.imports(now, python) if found not in had]


def _under(folder: Path, names: list[str]) -> list[Path]:
    """The code files that these names end at below folder: a file of the last name, or what stands for a folder of it."""
    where = folder.joinpath(*names[:-1])
    found = [entry for entry in (where.iterdir() if where.is_dir() else []) if entry.name.split(".")[0] == names[-1]]
    inside = [entry for package in found if package.is_dir() for entry in package.iterdir()
              if entry.name.split(".")[0] in verify_scope._FOLDER]
    return [entry for entry in (*found, *inside) if entry.is_file() and _code(entry.name)]


def _ends_at(project: Path, importer: str, names: list[str], inner: bool) -> list[str]:
    """The files of the project that an import may end at, named from the project."""
    names = [name for name in names if name not in ("", ".", "..")]
    tries = [names, names[:-1]] if inner else [names]
    folders = [project / folder for folder in PurePosixPath(importer).parents]
    return sorted({entry.relative_to(project).as_posix() for folder in folders for parts in tries if parts for entry in _under(folder, parts)})


def _rules(project: Path, paths: list[str]) -> dict[str, str]:
    """{path: the ignore file, line and pattern} for those of the paths that git ignores and has in no commit to come: it
    answers for none that is in the index."""
    asked = subprocess.run(["git", "-C", str(project), "check-ignore", "-v", "-z", "--stdin"], capture_output=True, check=False,
                           input="\0".join(paths).encode("utf-8", "surrogateescape"))
    fields = asked.stdout.decode("utf-8", "surrogateescape").split("\0")
    rows = zip(*[iter(fields)] * 4)  # source, line, pattern, path
    return {path: f"{source}:{line} `{pattern}`" for source, line, pattern, path in rows if not pattern.startswith("!")}


def found(ctx: Context, record: dict) -> list[dict]:
    """[{file, rule, by}] for the ignored files the run's own change newly imports. An import that ends at a file git has,
    alone or beside an ignored one, is none."""
    project, start = ctx.project, unmerged.own_start(ctx, record)
    ends = {(path, tuple(names)): _ends_at(project, path, names, inner)
            for path in fair_base.changed_paths(project, start) if _code(path)
            for names, inner in _new_imports(project, start, path)}
    rules = _rules(project, sorted({file for files in ends.values() for file in files})) if any(ends.values()) else {}
    lone = {file: path for (path, _names), files in ends.items() if files and all(file in rules for file in files) for file in files}
    return [{"file": file, "rule": rules[file], "by": path} for file, path in sorted(lone.items())]


def _said(record: dict, file: str) -> bool:
    """Whether a line of the run's assumptions names the file, or a folder it lies in, as generated or left out."""
    places = [file, *(f"{folder}/" for folder in PurePosixPath(file).parents if folder.name)]
    return any(_LEFT_OUT.search(text) and any(place in text for place in places) for text in assume.texts(record))


def refuse(ctx: Context, record: dict, session: str) -> None:
    """Refuse a run whose change imports code that no commit holds, and name both ways out."""
    left = [item for item in found(ctx, record) if not _said(record, item["file"])]
    if not left:
        return
    ticket, first = record["ticket"], left[0]["file"]
    named = "; ".join(f"{item['file']}, ignored by {item['rule']} and imported by {item['by']}" for item in left[:SHOWN])
    more = f"; {len(left) - SHOWN} more" if len(left) > SHOWN else ""
    raise FactoryError("uncommitted", f"the change imports code that git ignores, so no commit of {record['branch']} holds it: {named}"
                       f"{more}. Commit it (git add -f {first}, then git commit), then factory verify {ticket} --session {session} and "
                       f"seal again. If it is generated and stays out of the commits, say so on the run, with factory assume {ticket} "
                       f"--session {session} <<'TEXT' and a line `- {first} is generated and left out of the commits, because <what makes "
                       "it>`; the director reads that line")
