"""Seeded-defect repos for the model-free audit test (kinds comments, docs, deadcode).

Each planted defect and each look-alike is a (kind, path, needle) label: the needle is text on
the line the finding must cite. Labels are written here, beside the repo text, and the test
scores the kernel candidates against them; MODEL_ONLY labels are left to the model read. The
detector and the seeds share an author, so this measures the rules as written, not their reach
on real repos.
"""

from __future__ import annotations

from pathlib import Path

from dynrepos import make_repo

FILES = {
    "pyproject.toml": (
        "[project]\nname = \"seeded\"\nversion = \"0.1.0\"\n\n"
        "[project.scripts]\nseeded = \"app.cli:cli_main\"\n"
    ),
    "app/__init__.py": "",
    "app/core.py": (
        "import os  # noqa\n"
        "import sys  # noqa: F401 re-exported for plugins that import it from here\n"
        "\n\n"
        "def _unused_helper(value):\n"
        "    return value * 2\n"
        "\n\n"
        "def orphan_public(value):\n"
        "    return value - 1\n"
        "\n\n"
        "def used_helper(value):\n"
        "    return value + 1\n"
        "\n\n"
        "def total(values):\n"
        "    result = 0\n"
        "    for value in values:\n"
        "        # increment the result\n"
        "        result += used_helper(value)\n"
        "    # TODO: handle negative values\n"
        "    # TODO(#12): handle overflow\n"
        "    # retry once because the store drops the first write\n"
        "    result = result + 0\n"
        "    # return the result\n"
        "    return result\n"
        "\n\n"
        "def handle_event(event):\n"
        "    return event\n"
        "\n\n"
        "DISPATCH = {\"event\": \"handle_event\"}\n"
        "print(os.sep)\n"
    ),
    "app/cli.py": (
        "import sys\n"
        "\n"
        "from app import core\n"
        "from app.core import total\n"
        "\n\n"
        "def by_name(name):\n"
        "    return getattr(core, f\"handle_{name}\")\n"
        "\n\n"
        "def cli_main():\n"
        "    print(total([1, 2]), by_name('event'))\n"
    ),
    "tests/test_core.py": (
        "from app.core import total\n"
        "\n\n"
        "def test_total():\n"
        "    assert total([1]) == 2\n"
    ),
    "package.json": (
        '{\n  "name": "seeded-web",\n  "version": "0.1.0",\n'
        '  "scripts": {\n    "test": "node --test",\n    "build": "node build.js"\n  },\n'
        '  "dependencies": {\n    "left-pad": "1.3.0",\n    "express": "4.19.2"\n  }\n}\n'
    ),
    "web/util.js": (
        "const express = require('express');\n"
        "\n"
        "function deadThing(x) {\n"
        "  return x * 3;\n"
        "}\n"
        "\n"
        "function liveThing(x) {\n"
        "  return x + 3;\n"
        "}\n"
        "\n"
        "function viaString(x) {\n"
        "  return x;\n"
        "}\n"
        "\n"
        "function step(count) {\n"
        "  // increment count\n"
        "  count += 1;\n"
        "  // TODO fix this later\n"
        "  // eslint-disable-next-line\n"
        "  const unused = 1;\n"
        "  // eslint-disable-next-line no-console -- the CLI prints its result\n"
        "  console.log(unused);\n"
        "  // keep the count small since callers index an array with it\n"
        "  return count % 4;\n"
        "}\n"
        "\n"
        "module.exports = { liveThing, step, express, names: ['viaString'] };\n"
    ),
    "web/index.js": "const { liveThing, step } = require('./util');\nconsole.log(liveThing(1), step(2));\n",
    "build.js": "console.log('build');\n",
    "Makefile": "test:\n\tpython3 -m pytest -q\n",
    "docs/real.md": "# Real\n\nA real page.\n",
    "README.md": (
        "# Seeded\n\n"
        "## Usage\n\n"
        "Read the [guide](docs/guide.md) first.\n"
        "Then read the [real page](docs/real.md).\n"
        "Build with `npm run build:prod`.\n"
        "Build with `npm run build`.\n"
        "Deploy with `make deploy`.\n"
        "Test with `make test`.\n"
        "The entry point was `app/old_module.py`.\n"
        "The core lives in `app/core.py`.\n"
        "See [the setup section](#setup-steps).\n"
        "See [usage](#usage).\n"
        "Call `compute_grand_total()` for the sum.\n"
        "Call `total()` for the sum.\n"
        "Copy `path/to/your/config.toml` and edit it.\n"
        "Visit [the site](https://example.com/docs).\n"
    ),
}

PLANTED = [
    ("comments", "app/core.py", "import os  # noqa"),
    ("comments", "app/core.py", "# TODO: handle negative values"),
    ("comments", "web/util.js", "// TODO fix this later"),
    ("comments", "web/util.js", "// eslint-disable-next-line\n"),
    ("docs", "README.md", "docs/guide.md"),
    ("docs", "README.md", "build:prod"),
    ("docs", "README.md", "make deploy"),
    ("docs", "README.md", "app/old_module.py"),
    ("docs", "README.md", "#setup-steps"),
    ("deadcode", "app/core.py", "def _unused_helper"),
    ("deadcode", "app/core.py", "def orphan_public"),
    ("deadcode", "web/util.js", "function deadThing"),
    ("deadcode", "package.json", '"left-pad"'),
]

# Reading-class defects: the kernel leaves these to the model read, so they are not scored here.
MODEL_ONLY = [
    ("comments", "app/core.py", "# increment the result"),
    ("comments", "app/core.py", "# return the result"),
    ("comments", "web/util.js", "// increment count"),
    ("docs", "README.md", "compute_grand_total"),
]

LOOK_ALIKES = [
    ("comments", "app/core.py", "import sys  # noqa: F401"),
    ("comments", "app/core.py", "# TODO(#12)"),
    ("comments", "app/core.py", "# retry once because"),
    ("comments", "web/util.js", "no-console -- the CLI"),
    ("comments", "web/util.js", "// keep the count small"),
    ("docs", "README.md", "docs/real.md"),
    ("docs", "README.md", "npm run build`"),
    ("docs", "README.md", "make test"),
    ("docs", "README.md", "app/core.py"),
    ("docs", "README.md", "#usage"),
    ("docs", "README.md", "`total()`"),
    ("docs", "README.md", "path/to/your"),
    ("docs", "README.md", "example.com"),
    ("deadcode", "app/core.py", "def used_helper"),
    ("deadcode", "app/core.py", "def handle_event"),
    ("deadcode", "app/cli.py", "def by_name"),
    ("deadcode", "app/cli.py", "def cli_main"),
    ("deadcode", "tests/test_core.py", "def test_total"),
    ("deadcode", "web/util.js", "function liveThing"),
    ("deadcode", "web/util.js", "function viaString"),
    ("deadcode", "package.json", '"express"'),
]


def build(root: Path) -> Path:
    return make_repo(root, FILES)


def resolve(root: Path, labels: list[tuple[str, str, str]]) -> set[tuple[str, str, int]]:
    """(kind, path, line) for each label; a needle ending in a newline matches a whole line end."""
    found = set()
    for kind, rel, needle in labels:
        lines = (root / rel).read_text(encoding="utf-8").splitlines()
        exact = needle.endswith("\n")
        hits = [n for n, line in enumerate(lines, 1)
                if (line.strip() == needle.strip() if exact else needle in line)]
        assert len(hits) == 1, f"label {needle!r} matches lines {hits} in {rel}"
        found.add((kind, rel, hits[0]))
    return found
