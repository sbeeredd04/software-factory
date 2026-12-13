"""Second seeded-defect repo: the causes the first blind recall test missed, with new examples.

Same label format as `seeded_audit`: (kind, path, needle), the needle being text on the line the
finding must cite. Covers JSX block comments, suppressions with the reason above, error-code-only
suppressions, CLI subcommands and flags in docs, paths under a missing top directory, Python
methods, CommonJS export lists, names that appear only in comments, and run-time lookups across
files. Reading-class labels (commented-out code, paraphrased restatements, code names without
parens, component props) sit in MODEL_ONLY: they are for the model read, not the kernel.
"""

from __future__ import annotations

from pathlib import Path

from dynrepos import make_repo

FILES = {
    "pyproject.toml": (
        "[project]\nname = \"ledger\"\nversion = \"0.1.0\"\n\n"
        "[project.scripts]\nledger = \"ledger.cli:main\"\n"
    ),
    "ledger/__init__.py": "",
    "ledger/book.py": (
        "# Copyright 2025 Ledger Authors. Licensed under the Apache License 2.0.\n"
        "\"\"\"Book keeping: walk the entries and sum them.\"\"\"\n"
        "import json\n"
        "import decimal  # type: ignore[import-untyped]\n"
        "# the vendored stubs are stale and lack Context\n"
        "import fractions  # type: ignore\n"
        "import random  # type: ignore\n"
        "\n\n"
        "class Book:\n"
        "    def __init__(self, entries):\n"
        "        self.entries = entries\n"
        "\n"
        "    def balance(self):\n"
        "        total = 0\n"
        "        # walk through the entries\n"
        "        for entry in self.entries:\n"
        "            total += self._amount(entry)\n"
        "        return total\n"
        "\n"
        "    def _amount(self, entry):\n"
        "        # decode the stored amount\n"
        "        value = json.loads(entry)\n"
        "        # amounts are stored in cents so rounding never drifts\n"
        "        cents = value[\"cents\"]\n"
        "        return cents\n"
        "\n"
        "    def _reconcile(self, other):\n"
        "        return self.entries == other.entries\n"
        "\n"
        "    def to_ledger_csv(self):\n"
        "        return \",\".join(self.entries)\n"
        "\n\n"
        "class Encoder(json.JSONEncoder):\n"
        "    def default(self, o):\n"
        "        return str(o)\n"
        "\n"
        "    def flatten_nested(self, o):\n"
        "        return o\n"
        "\n\n"
        "def summarise(book):\n"
        "    # report = build_report(book)\n"
        "    # mail_report(report, to=\"finance\")\n"
        "    # Example:\n"
        "    #     summarise(Book([]))\n"
        "    return book.balance(), decimal, fractions, random, Encoder\n"
        "\n\n"
        "def cmd_close(book):\n"
        "    return summarise(book)\n"
        "\n\n"
        "def cmd_reopen(book):\n"
        "    return book\n"
    ),
    "ledger/cli.py": (
        "import argparse\n"
        "\n"
        "from ledger import book as books\n"
        "\n\n"
        "def _unused_parser_hook(parser):\n"
        "    return parser\n"
        "\n\n"
        "def main(argv=None):\n"
        "    parser = argparse.ArgumentParser(prog=\"ledger\")\n"
        "    sub = parser.add_subparsers(dest=\"command\")\n"
        "    close = sub.add_parser(\"close\")\n"
        "    close.add_argument(\"--period\")\n"
        "    close.add_argument(\"--dry-run\", action=\"store_true\")\n"
        "    sub.add_parser(\"reopen\")\n"
        "    args = parser.parse_args(argv)\n"
        "    handler = getattr(books, f\"cmd_{args.command}\")\n"
        "    return handler(books.Book([]))\n"
    ),
    "package.json": (
        '{\n  "name": "ledger-web",\n  "version": "0.1.0",\n  "main": "web/index.js",\n'
        '  "scripts": {\n    "test": "node --test"\n  }\n}\n'
    ),
    "web/money.js": (
        "function formatCents(cents) {\n"
        "  return (cents / 100).toFixed(2);\n"
        "}\n"
        "\n"
        "function roundHalfEven(cents) {\n"
        "  return Math.round(cents);\n"
        "}\n"
        "\n"
        "function legacyRound(cents) {\n"
        "  return Math.floor(cents);\n"
        "}\n"
        "\n"
        "module.exports = { formatCents, roundHalfEven };\n"
    ),
    "web/index.js": (
        "const { formatCents } = require('./money');\n"
        "\n"
        "async function showTotal(el, cents) {\n"
        "  // legacyRound(cents) was used before the switch to integer cents\n"
        "  // el.textContent = legacyRound(cents);\n"
        "  // format the cents for display\n"
        "  el.textContent = formatCents(cents);\n"
        "  /* await refreshBadge(el); */\n"
        "  const widget = await import('./widgets/' + el.dataset.kind + '.js');\n"
        "  return widget;\n"
        "}\n"
        "\n"
        "module.exports = { showTotal };\n"
    ),
    "web/widgets/spark.js": "export default function sparkWidget(el) {\n  return el;\n}\n",
    "web/shout.js": "function shout(text) {\n  return text.toUpperCase();\n}\n\nmodule.exports = { shout };\n",
    "web/Pill.tsx": (
        "type PillProps = {\n  text: string;\n  tone?: 'ok' | 'bad';\n  onPick?: (id: string) => void;\n};\n"
        "\n"
        "export function Pill({ text, tone, onPick }: PillProps) {\n"
        "  // eslint-disable-next-line react/no-danger\n"
        "  const html = text;\n"
        "  return (\n"
        "    <span className={tone} onClick={() => onPick?.(text)}>\n"
        "      {/* TODO swap for the design token colours */}\n"
        "      {/* FIXME see https://example.com/issues/7 */}\n"
        "      {html}\n"
        "    </span>\n"
        "  );\n"
        "}\n"
    ),
    "web/app.tsx": "import { Pill } from './Pill';\n\nexport const view = <Pill text=\"a\" tone=\"ok\" />;\n",
    "README.md": (
        "# Ledger\n\n"
        "Close a period with `ledger close --period 2025-01`.\n"
        "Preview with `ledger close --dry-run`.\n"
        "Undo with `ledger reopen`.\n"
        "Archive old books with `ledger archive`.\n"
        "Force a close with `ledger close --force`.\n"
        "The `--period` flag takes a month.\n"
        "The `--quiet` flag silences output.\n"
        "Git users may know `git commit --amend`.\n"
        "\n"
        "## Code\n\n"
        "Call `Book.balance()` for the total.\n"
        "Call `Book.reconcile_all(other)` to compare two books.\n"
        "The `books.merge_books` helper joins two books.\n"
        "Rows go through `ledgerRowFilter` first.\n"
        "Use `json.dumps` to save.\n"
        "Seed the data with `tools/load_fixtures.py`.\n"
        "Keep `path/to/your/book.json` private.\n"
        "\n"
        "## Pill\n\n"
        "| Prop | Meaning |\n"
        "| --- | --- |\n"
        "| `text` | the label |\n"
        "| `size` | small or large |\n"
        "\n"
        "Set the `tone` prop for colour.\n"
        "The `glow` prop adds a halo.\n"
        "\n"
        "```tsx\n"
        "<Pill text=\"paid\" tone=\"ok\" />\n"
        "<Pill\n"
        "  text=\"late\"\n"
        "  blink\n"
        "/>\n"
        "```\n"
        "\n"
        "```sh\n"
        "ledger close --period 2025-02 --notify\n"
        "```\n"
    ),
}

PLANTED = [
    ("comments", "ledger/book.py", "import random  # type: ignore"),
    ("comments", "ledger/book.py", "import decimal  # type: ignore[import-untyped]"),
    ("comments", "web/Pill.tsx", "TODO swap for the design token"),
    ("comments", "web/Pill.tsx", "eslint-disable-next-line react/no-danger"),
    ("docs", "README.md", "ledger archive"),
    ("docs", "README.md", "--force"),
    ("docs", "README.md", "--quiet"),
    ("docs", "README.md", "tools/load_fixtures.py"),
    ("docs", "README.md", "--notify"),
    ("deadcode", "ledger/book.py", "def _reconcile"),
    ("deadcode", "ledger/book.py", "def to_ledger_csv"),
    ("deadcode", "ledger/cli.py", "def _unused_parser_hook"),
    ("deadcode", "web/money.js", "function roundHalfEven"),
    ("deadcode", "web/money.js", "function legacyRound"),
    ("deadcode", "web/shout.js", "function shout"),
]

# Reading-class defects (restatements, commented-out code, removed symbols, component props):
# the kernel leaves these to the model read, so they are not scored here.
MODEL_ONLY = [
    ("comments", "ledger/book.py", "# walk through the entries"),
    ("comments", "ledger/book.py", "# decode the stored amount"),
    ("comments", "ledger/book.py", "# report = build_report(book)"),
    ("comments", "web/index.js", "// el.textContent = legacyRound(cents);"),
    ("comments", "web/index.js", "// format the cents for display"),
    ("comments", "web/index.js", "/* await refreshBadge(el); */"),
    ("docs", "README.md", "reconcile_all"),
    ("docs", "README.md", "books.merge_books"),
    ("docs", "README.md", "ledgerRowFilter"),
    ("docs", "README.md", "| `size`"),
    ("docs", "README.md", "`glow` prop"),
    ("docs", "README.md", "  blink"),
]

LOOK_ALIKES = [
    ("comments", "ledger/book.py", "# Copyright 2025"),
    ("comments", "ledger/book.py", "import fractions  # type: ignore"),
    ("comments", "ledger/book.py", "# amounts are stored in cents"),
    ("comments", "ledger/book.py", "#     summarise(Book([]))"),
    ("comments", "web/index.js", "// legacyRound(cents) was used"),
    ("comments", "web/Pill.tsx", "FIXME see https"),
    ("docs", "README.md", "--period 2025-01"),
    ("docs", "README.md", "--dry-run"),
    ("docs", "README.md", "ledger reopen"),
    ("docs", "README.md", "The `--period` flag"),
    ("docs", "README.md", "git commit --amend"),
    ("docs", "README.md", "Book.balance()"),
    ("docs", "README.md", "json.dumps"),
    ("docs", "README.md", "path/to/your"),
    ("docs", "README.md", "| `text`"),
    ("docs", "README.md", "`tone` prop"),
    ("docs", "README.md", "<Pill text=\"paid\""),
    ("deadcode", "ledger/book.py", "def balance"),
    ("deadcode", "ledger/book.py", "def _amount"),
    ("deadcode", "ledger/book.py", "def default"),
    ("deadcode", "ledger/book.py", "def cmd_reopen"),
    ("deadcode", "ledger/book.py", "def cmd_close"),
    ("deadcode", "ledger/cli.py", "def main"),
    ("deadcode", "web/money.js", "function formatCents"),
    ("deadcode", "web/index.js", "async function showTotal"),
    ("deadcode", "web/widgets/spark.js", "sparkWidget"),
    ("deadcode", "web/Pill.tsx", "export function Pill"),
]


def build(root: Path) -> Path:
    return make_repo(root, FILES)
