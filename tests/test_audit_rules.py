"""One test per cause the first blind recall test found, each with its own new example."""

from __future__ import annotations

from pathlib import Path

import pytest

from dynrepos import make_repo
from factory_cli import audit_comments, audit_dead, audit_refs, facts


def _rules(rel: str, text: str) -> dict[int, str]:
    return {f["line"]: f["rule"] for f in audit_comments.scan_file(rel, text, set())}


def test_jsx_block_comment_todo_is_scanned():
    text = "const v = (\n  <ul>\n    {/* TODO paginate */}\n  </ul>\n);\n"
    assert _rules("a.tsx", text) == {3: "todo_no_ticket"}


def test_docstrings_and_strings_are_not_comments():
    text = 'def f(rows):\n    """TODO: loop over the rows."""\n    marker = "# noqa"\n    return rows\n'
    assert _rules("a.py", text) == {}


@pytest.mark.parametrize("rel, text", [
    ("a.py", "# the generated client has no stubs yet\nimport client  # type: ignore\n"),
    ("a.py", "import client  # type: ignore[import-not-found]\n"),
    ("a.ts", "// the SDK types lag one release behind\n// @ts-expect-error\nsdk.call();\n"),
])
def test_reasoned_suppressions_are_kept(rel, text):
    assert "bare_suppression" not in _rules(rel, text).values()


@pytest.mark.parametrize("rel, text", [
    ("a.py", "import client  # type: ignore\n"),
    ("a.py", "token = read()  # nosec\n"),
    ("a.py", "value = load()  # pyright: ignore\n"),
    ("a.ts", "// @ts-nocheck\nexport const a = 1;\n"),
    ("a.go", "x := f() //nolint\n"),
])
def test_bare_suppressions_are_found(rel, text):
    assert _rules(rel, text) == {1: "bare_suppression"}


@pytest.mark.parametrize("rel, text", [
    ("a.py", "import late  # noqa: E402\n"),
    ("a.py", "def f(a, b, c, d, e, g):  # pylint: disable=too-many-arguments\n    return a\n"),
    ("a.py", "x = obj.extra  # type: ignore[attr-defined]\n"),
    ("a.js", "// eslint-disable-next-line no-console\nconsole.log(1);\n"),
])
def test_an_error_code_alone_is_its_own_rule(rel, text):
    assert _rules(rel, text) == {1: "code_only_suppression"}


def test_a_repo_can_count_an_error_code_as_a_reason():
    found = audit_comments.scan_file("a.py", "import late  # noqa: E402\n", set(), code_is_reason=True)
    assert found == []


@pytest.mark.parametrize("text", [
    "import late  # noqa: E402 -- the plugin path is set by conftest first\n",
    "// eslint-disable-next-line no-console -- the CLI prints by design\nconsole.log(1);\n",
])
def test_a_code_with_a_reason_is_kept(text):
    assert _rules("a.js" if text.startswith("//") else "a.py", text) == {}


DOCS_REPO = {
    "pyproject.toml": "[project]\nname = \"tally\"\nversion = \"0.1.0\"\n\n[project.scripts]\ntally = \"tally.cli:run\"\n",
    "tally/__init__.py": "",
    "tally/cli.py": (
        "import argparse\n\n\ndef run():\n    p = argparse.ArgumentParser()\n    s = p.add_subparsers()\n"
        "    add = s.add_parser(\"count\")\n    add.add_argument(\"--unique\")\n    p.parse_args()\n\n\n"
        "class Counter:\n    def tally_rows(self, rows):\n        return len(rows)\n"
    ),
    "web/Meter.tsx": "export function Meter({ value, max }: { value: number; max: number }) {\n  return value / max;\n}\n",
    "README.md": (
        "# Tally\n\n"
        "Run `tally count --unique`.\n"
        "Run `tally purge`.\n"
        "Run `tally count --since 2d`.\n"
        "Call `Counter.tally_rows(rows)`.\n"
        "Call `Counter.drop_rows(rows)`.\n"
        "Rows pass through the `rowSieve` helper first.\n"
        "See `fixtures/rows.csv`.\n"
        "Render `<Meter value={3} max={5} />` or `<Meter value={3} label=\"x\" />`.\n"
        "Name a test after its behaviour, for example `rows_keep_order`.\n"
        "There is no `rowCache` setting.\n"
        "Read `stats.mean_value` from the response.\n"
    ),
}


@pytest.fixture(scope="module")
def docs_findings(tmp_path_factory) -> dict[int, str]:
    root = make_repo(tmp_path_factory.mktemp("docs") / "repo", DOCS_REPO)
    found = audit_refs.collect(root, facts.git_files(root), instruction=False)["findings"]
    return {f["line"]: f["rule"] for f in found}


@pytest.mark.parametrize("line, rule", [(4, "unknown_subcommand"), (5, "unknown_flag"), (9, "stale_path")])
def test_doc_claims_checked_against_code(docs_findings, line, rule):
    assert docs_findings.get(line) == rule


@pytest.mark.parametrize("line", [7, 8, 10, 11, 12, 13])
def test_symbols_and_props_are_left_to_the_model(docs_findings, line):
    assert line not in docs_findings


@pytest.mark.parametrize("line", [3, 6])
def test_valid_doc_claims_pass(docs_findings, line):
    assert line not in docs_findings


DEAD_REPO = {
    "svc/__init__.py": "",
    "svc/jobs.py": (
        "class Runner:\n    def start(self):\n        return self._tick()\n\n"
        "    def _tick(self):\n        return 1\n\n    def _drain(self):\n        return 0\n\n\n"
        "def op_resize(x):\n    return x\n\n\n"
        "def helper_unused(x):\n    return x\n"
    ),
    "svc/main.py": (
        "from svc import jobs\n\n\n"
        "def main(name):\n    return getattr(jobs, f\"op_{name}\")(jobs.Runner().start())\n"
    ),
    "package.json": '{\n  "name": "w",\n  "version": "1.0.0",\n  "main": "lib/index.js"\n}\n',
    "lib/index.js": "const { pad } = require('./text');\n// trimEnds(s) is gone\nconsole.log(pad('x'));\n",
    "lib/text.js": (
        "function pad(s) {\n  return ' ' + s;\n}\n\nfunction trimEnds(s) {\n  return s.trim();\n}\n\n"
        "module.exports = { pad, trimEnds };\n"
    ),
    "lib/unused.js": "function noop() {}\n\nmodule.exports = { noop };\n",
}


@pytest.fixture(scope="module")
def dead(tmp_path_factory) -> dict:
    root = make_repo(tmp_path_factory.mktemp("dead") / "repo", DEAD_REPO)
    out = audit_dead.collect(root, facts.git_files(root))
    return {"dead": {(f["path"], f["line"]) for f in out["findings"]},
            "doubt": {(f["path"], f["line"]) for f in out["doubt"]}}


@pytest.mark.parametrize("where", [
    ("svc/jobs.py", 8),       # unused private method
    ("svc/jobs.py", 16),      # unused function in a module another file looks up by prefix
    ("lib/text.js", 5),       # only exported in module.exports and named in a comment
    ("lib/unused.js", 1),     # a module nobody requires
])
def test_dead_code_found(dead, where):
    assert where in dead["dead"]


@pytest.mark.parametrize("where", [("svc/jobs.py", 2), ("svc/jobs.py", 5), ("lib/text.js", 1)])
def test_used_code_not_flagged(dead, where):
    assert where not in dead["dead"]


def test_prefixed_lookup_from_another_file_is_doubt(dead):
    assert ("svc/jobs.py", 12) in dead["doubt"] and ("svc/jobs.py", 12) not in dead["dead"]


GAPS_REPO = {
    "tool.py": (
        "import argparse\n\nPRESETS = {\"sort\": 1}\n\n\n"
        "def build():\n    p = argparse.ArgumentParser()\n    p.add_argument(\"--limit\")\n    return p\n"
    ),
    "errors.py": "class QuotaError(Exception):\n    def explain(self):\n        return 'over quota'\n",
    "web/Card.tsx": (
        "type CardProps = { title: string; dense?: boolean };\n\n"
        "export function Card(props: CardProps) {\n  return props.title;\n}\n"
    ),
    "package.json": '{\n  "name": "g",\n  "version": "1.0.0",\n  "scripts": {\n    "format": "prettier ."\n  }\n}\n',
    "web/format.js": "function tidy(s) {\n  return s;\n}\n\nmodule.exports = { tidy };\n",
    "README.md": (
        "# Gaps\n\n"
        "Run `python tool.py --sort`.\n"
        "Run `python tool.py --limit 3`.\n"
        "Render `<Card title=\"a\" glossy />`.\n"
        "```\ntool.py           sorts the rows\n```\n"
    ),
}


@pytest.fixture(scope="module")
def gaps(tmp_path_factory) -> dict:
    root = make_repo(tmp_path_factory.mktemp("gaps") / "repo", GAPS_REPO)
    files = facts.git_files(root)
    docs = {f["line"]: f["rule"] for f in audit_refs.collect(root, files, instruction=False)["findings"]}
    out = audit_dead.collect(root, files)
    return {"docs": docs, "dead": {(f["path"], f["line"]) for f in out["findings"]}}


def test_flag_of_a_script_run_by_path_is_checked(gaps):
    assert gaps["docs"].get(3) == "unknown_flag" and 4 not in gaps["docs"]


def test_aligned_file_listing_is_not_a_command(gaps):
    assert 7 not in gaps["docs"]


def test_unused_method_of_an_exception_class_is_dead(gaps):
    assert ("errors.py", 2) in gaps["dead"]


def test_a_script_name_does_not_make_a_module_an_entry(gaps):
    assert ("web/format.js", 1) in gaps["dead"]


MODULES_REPO = {
    "pyproject.toml": '[project]\nname = "kit"\n\n[project.scripts]\nkit = "kit.cli:run"\n',
    "README.md": "Run `python -m kit.report` or `python tools/seed.py`.\n",
    "kit/__init__.py": "from .core import retry\n",
    "kit/core.py": "def retry(f):\n    return f\n",
    "kit/compat.py": "def old_retry(f):\n    return f\n",
    "kit/cli.py": "def run():\n    return 0\n",
    "kit/report.py": "def make():\n    return 1\n",
    "kit/job.py": "def go():\n    return 2\n\n\nif __name__ == \"__main__\":\n    go()\n",
    "kit/plugins/__init__.py": "import importlib\n\n\ndef load(n):\n    return importlib.import_module(f\"kit.plugins.{n}\")\n",
    "kit/plugins/csv.py": "def read():\n    return 3\n",
    "kit/util.py": "def helper():\n    return 4\n",
    "kit/svc.py": "from . import util\n\n\ndef serve():\n    return util.helper()\n",
    "tests/test_svc.py": "from kit.svc import serve\n\n\ndef test_serve():\n    assert serve() == 4\n",
    "tools/seed.py": "def seed():\n    return 5\n",
}


@pytest.fixture(scope="module")
def modules(tmp_path_factory) -> dict:
    root = make_repo(tmp_path_factory.mktemp("modules") / "repo", MODULES_REPO)
    out = audit_dead.collect(root, facts.git_files(root))
    pick = lambda items: {f["path"] for f in items if f["rule"] == "unreferenced_module"}  # noqa: E731
    return {"dead": pick(out["findings"]), "doubt": pick(out["doubt"])}


def test_a_python_module_nothing_imports_is_dead(modules):
    assert modules["dead"] == {"kit/compat.py"}


@pytest.mark.parametrize("rel", ["kit/__init__.py", "kit/core.py", "kit/cli.py", "kit/report.py", "kit/job.py",
                                 "kit/util.py", "kit/svc.py", "tests/test_svc.py", "tools/seed.py"])
def test_imported_modules_and_entry_points_are_not_dead(modules, rel):
    assert rel not in modules["dead"] | modules["doubt"]


def test_a_module_a_run_time_import_can_load_is_doubt(modules):
    assert "kit/plugins/csv.py" in modules["doubt"]
