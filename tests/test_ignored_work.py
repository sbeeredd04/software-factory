"""Code that the change imports and git ignores is work that no commit holds: seal refuses it, names the file, the rule
that ignores it and both ways out. A dependency, build output beside its source, an import from before the change and a
file that the run's assumptions name as generated are right work, and pass."""

from __future__ import annotations

from pathlib import Path

import pytest
from conftest import git
from test_land import finish, integration, land, record, start
from test_lean import SESSION, TICKET
from test_overturned import write
from test_seal_completes import built, seal, verify

STATS = "def mean(items):\n    return sum(items) / len(items)\n"


def worked(cli, project: Path, ignore: str, files: dict[str, str], before: dict[str, str] | None = None) -> tuple[int, dict]:
    """A run whose change adds these files with `git add .`, in a project that ignores what the lines of ignore name;
    what seal says once verify has passed. before: what the project held when the run began."""
    (project / ".gitignore").write_text(ignore, encoding="utf-8")
    write(project, before or {})
    git(project, "add", "-A")
    git(project, "commit", "-q", "--allow-empty", "-m", "chore: what git ignores")
    built(cli, project)
    for name, text in files.items():
        (project / name).parent.mkdir(parents=True, exist_ok=True)
        (project / name).write_text(text, encoding="utf-8")
    git(project, "add", ".")
    git(project, "commit", "-q", "-m", "feat: the rest")
    assert verify(cli, project)[1]["verdict"] == "pass"
    return seal(cli, project)


def refused(result: tuple[int, dict]) -> str:
    code, data = result
    assert (code, (data.get("error") or {}).get("code")) == (1, "uncommitted"), data
    return data["error"]["message"]


def test_seal_refuses_a_change_that_imports_code_git_ignores(cli, project: Path):
    said = refused(worked(cli, project, "lib/\n", {"lib/stats.py": STATS, "price.py": "from lib.stats import mean\n"}))
    assert "lib/stats.py, ignored by .gitignore:1 `lib/` and imported by price.py" in said
    assert "git add -f lib/stats.py" in said and f"factory assume {TICKET}" in said


def test_the_file_committed_and_verified_again_seals(cli, project: Path):
    refused(worked(cli, project, "lib/\n", {"lib/stats.py": STATS, "price.py": "from lib.stats import mean\n"}))
    git(project, "add", "-f", "lib/stats.py")
    git(project, "commit", "-q", "-m", "feat: the file git passed over")
    assert seal(cli, project)[1]["error"]["code"] == "patch_changed"
    assert verify(cli, project)[1]["verdict"] == "pass"
    assert seal(cli, project)[1]["phase"] == "done"


def test_a_generated_file_that_the_run_names_as_left_out_passes_and_the_director_reads_the_line(cli, project: Path):
    files = {"build/schema.py": "FIELDS = ['a']\n", "price.py": "from build.schema import FIELDS\n"}
    refused(worked(cli, project, "build/\n", files))
    line = "build/schema.py is generated and left out of the commits, because make schema writes it"
    assert cli(project, "assume", TICKET, "--session", SESSION, stdin=f"- {line}\n")[0] == 0
    code, data = seal(cli, project)
    assert (code, data["phase"]) == (0, "done"), data
    assert f"1. {line}" in data["report"]["say"]


def test_an_assumption_that_only_names_the_file_does_not_let_it_through(cli, project: Path):
    refused(worked(cli, project, "lib/\n", {"lib/stats.py": STATS, "price.py": "from lib.stats import mean\n"}))
    assert cli(project, "assume", TICKET, "--session", SESSION, stdin="- lib/stats.py holds the mean, because the ask wants one\n")[0] == 0
    refused(seal(cli, project))


def test_a_lane_does_not_land_what_no_commit_holds(cli, project: Path):
    """The merge would bring the import into the shared branch and leave the file behind in the lane."""
    integration(cli, project)
    (project / ".gitignore").write_text("lib/\n", encoding="utf-8")
    git(project, "add", ".gitignore")
    git(project, "commit", "-q", "-m", "chore: what git ignores")
    lane = start(cli, project, "t1", "grep -qx new value.txt")
    (lane / "lib").mkdir()
    (lane / "lib" / "stats.py").write_text(STATS, encoding="utf-8")
    finish(cli, lane, "t1", {"value.txt": "new\n", "price.py": "from lib.stats import mean\n"})
    tip = git(project, "rev-parse", "dev")
    assert "lib/stats.py" in refused(land(cli, lane, "t1"))
    assert (git(project, "rev-parse", "dev"), record(project, "t1")["phase"]) == (tip, "integrate")


@pytest.mark.parametrize(("ignore", "files"), [
    (".venv/\n", {".venv/lib/python3/site-packages/requests/__init__.py": "", "price.py": "import requests\n"}),
    ("node_modules/\n", {"node_modules/lodash/index.js": "", "price.js": "const _ = require('lodash')\n"}),
    ("*.js\n", {"src/rate.ts": "export const rate = 2\n", "src/rate.js": "exports.rate = 2\n",
                "src/price.ts": "import { rate } from './rate'\n"}),
    ("local.py\n", {"local.py": "KEY = 1\n", "price.py": "import json\n"}),
], ids=["an installed python package", "an installed node package", "build output beside its source", "an ignored file nobody imports"])
def test_right_work_beside_ignored_files_seals(cli, project: Path, ignore: str, files: dict[str, str]):
    code, data = worked(cli, project, ignore, files)
    assert (code, data.get("phase")) == (0, "done"), data


def test_an_import_that_the_old_text_had_already_is_no_finding(cli, project: Path):
    """The file is ignored on purpose, as local settings are, and the project imported it before the run began."""
    before = {"price.py": "from local import KEY\n"}
    files = {"local.py": "KEY = 1\n", "price.py": "from local import KEY\n\n\ndef price():\n    return KEY\n"}
    code, data = worked(cli, project, "local.py\n", files, before)
    assert (code, data.get("phase")) == (0, "done"), data


@pytest.mark.parametrize(("files", "named"), [
    ({"src/app/price.js": "const out = require('../gen/out')\n", "src/gen/out.js": "exports.x = 1\n"}, "src/gen/out.js"),
    ({"src/shop/price.py": "from shop.gen import rates\n", "src/shop/gen/rates.py": "RATE = 2\n"}, "src/shop/gen/rates.py"),
    ({"my app/price.js": "import x from './gen/out.js'\n", "my app/gen/out.js": "export default 1\n"}, "my app/gen/out.js"),
    ({"price.py": "import gen\n", "gen/__init__.py": "RATE = 2\n"}, "gen/__init__.py"),
], ids=["a folder beside the importer", "a package above the importer", "a name with a space", "a package by its folder"])
def test_an_ignored_file_is_found_from_the_folders_above_the_importer(cli, project: Path, files: dict[str, str], named: str):
    assert named in refused(worked(cli, project, "gen/\n", files))
