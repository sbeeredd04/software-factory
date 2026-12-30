"""Which files a command writes: running, reading or copying a protected file is no edit of it (protect.touched, ARCHITECTURE.md AD-7).

Commands here are only passed to the guard as strings; none is ever run.
"""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import PLUGIN, git

from factory_cli import guard
from factory_cli.common import Context
from test_authority_grants import guard as hook
from test_guard import EXAMPLE, frozen
from test_land import integration, start

FOLDER = str(Path(EXAMPLE).parent)
PY, WEB = f"{FOLDER}/accept-f.py", f"{FOLDER}/accept-web.ts"
RUN = {"accept-f.py": f"# run: python3 {PY}\nassert True\n", "accept-web.ts": f"// run: cd . && npx vitest run {WEB} --reporter=dot\n"}


def decision(project: Path, command: str) -> str | None:
    return guard.bash_decision(Context(project=project, plugin_root=PLUGIN), command, project)


@pytest.fixture
def held(project: Path) -> Path:
    """A project on a branch of its own with frozen examples, two of them with a run line."""
    git(project, "switch", "-q", "-c", "factory/t1")
    frozen(project)
    for name, text in RUN.items():
        (project / FOLDER / name).write_text(text, encoding="utf-8")
    return project


@pytest.mark.parametrize("command", [
    f"python3 {PY}", f"PYTHONPATH=. timeout 60 python3 -u -W ignore {PY} 2>&1 | tail -20", f"python3 $PWD/{PY}", f"cd {FOLDER} && python3 accept-f.py",
    f"sh {EXAMPLE}", f"bash -x {EXAMPLE}", f"bash -euo pipefail {EXAMPLE}", f"node {EXAMPLE}", f"ruby {EXAMPLE}", f". {EXAMPLE}", f"source {EXAMPLE}",
    f"python3 -B -m pytest -q {PY}", f"python3 -m unittest {PY}", f"npx vitest run {WEB} --reporter=dot", f"if ! python3 {PY}; then echo no; fi",
    f"for f in {FOLDER}/*; do python3 $f; done",
])
def test_running_an_example_is_no_edit(held: Path, command: str):
    """An agent told that an example fails runs it: by its own run line whatever the program, and with any interpreter."""
    assert decision(held, command) is None


@pytest.mark.parametrize("command", [
    f"cp {EXAMPLE} /tmp/try.md", f"cp -r {FOLDER} /tmp/", f"cp -t /tmp {EXAMPLE} {PY}", f"install -m 644 {EXAMPLE} /tmp/x", "cp .factory/runs/T-1.json /tmp/x",
    f"if [ -f {EXAMPLE} ]; then cat {EXAMPLE}; fi", f"[[ -f {EXAMPLE} ]] && ls", f"for f in {FOLDER}/*; do cat \"$f\"; cp \"$f\" /tmp/; done",
    f"{{ cat {EXAMPLE}; }}", f"timeout 5 cat {EXAMPLE}", f"eval cat {EXAMPLE}", f"ls {FOLDER} | xargs -n 1 cat {EXAMPLE}", f"diff {EXAMPLE} /tmp/x",
    f"echo 'rm {EXAMPLE}'", f"git commit -m 'sed -i s/a/b/ {EXAMPLE}; rm {EXAMPLE}'", f"sort {EXAMPLE} -o /tmp/x", f"sed -nE '/i/p' {EXAMPLE}",
])
def test_reading_or_copying_a_protected_file_is_no_edit(held: Path, command: str):
    assert decision(held, command) is None


@pytest.mark.parametrize("command", [
    f"cp /tmp/x {EXAMPLE}", f"cp -f {EXAMPLE} {PY}", f"cp -rt {FOLDER} /tmp/x", f"cp /tmp/accept-f.py {FOLDER}/", f"cd {FOLDER} && cp /tmp/accept-f.py .",
    f"install -m 644 /tmp/x {EXAMPLE}", f"mv {EXAMPLE} /tmp/x", f"mv /tmp/x {EXAMPLE}", f"sed -Ei 's/a/b/' {EXAMPLE}", f"sed -i.bak s/a/b/ {EXAMPLE}",
    f"perl -i -pe 's/a/b/' {EXAMPLE}", f"perl -pi -e 's/a/b/' {EXAMPLE}", f"ruby -i -pe 'x' {EXAMPLE}", f"python3 rewrite.py {EXAMPLE}",
    f"python3 {PY} {EXAMPLE}", f"python3 -c 'import sys; open(sys.argv[1], \"w\")' {EXAMPLE}", f"bash fix.sh {EXAMPLE}", f"python3 {PY} > {EXAMPLE}",
    f"python3 fix.py -m pytest {EXAMPLE}", f"npx prettier --write {WEB}", f"npx vitest run {WEB} --reporter=dot -u", f"python3 {PY} | tee {EXAMPLE}",
    f"sort /tmp/x -uo {EXAMPLE}", f"if true; then rm {EXAMPLE}; fi", f"for f in {FOLDER}/*; do sed -i s/a/b/ \"$f\"; done",
    f"for f in {EXAMPLE} /tmp/x; do cp /tmp/y ${{f}}; done", f"for f in accept-f.py; do bash -c \"rm {FOLDER}/$f\"; done",
])
def test_a_write_to_an_example_is_still_an_edit(held: Path, command: str):
    """The way round the freeze that an agent takes most often: rewrite it in place, copy over it, hand it to a script."""
    assert "re-run intake" in (decision(held, command) or "")


def test_in_a_lane_an_example_runs_and_stays_as_it_is(cli, project: Path):
    """The lane reads the shared examples, or a copy of its own, and has the same rules for both."""
    integration(cli, project)
    lane = start(cli, project, "t1", "test -f built.txt")
    shared, own = project / ".factory/tickets/t1/examples/accept-it.sh", lane / ".factory/tickets/t1/examples/accept-it.sh"
    own.parent.mkdir(parents=True, exist_ok=True)
    own.write_text("test -f built.txt\n", encoding="utf-8")
    for example in (shared, own, own.relative_to(lane)):
        assert hook(cli, lane, f"sh {example} && cp {example} /tmp/x") is None, example
        for command in (f"rm {example}", f"npx prettier --write {example}", f"cp /tmp/x {example}"):
            assert "re-run intake" in (hook(cli, lane, command) or ""), command
