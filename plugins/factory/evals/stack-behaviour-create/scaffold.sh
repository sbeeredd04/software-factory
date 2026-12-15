#!/usr/bin/env bash
# Seeds a project after `factory setup` whose run for export-csv has verified to a pass
# (phase integrate) on branch factory/export-csv with six commits: two refactor the store,
# two add the export feature and two add the export command. A bare repository inside .git
# stands in for origin, with main and dev pushed. The run record is made with the real CLI
# from this plugin, by the author session build-1. No GitHub remote exists, so gh calls fail.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
factory() {
  env -u CLAUDE_CODE_SESSION_ID -u FACTORY_UNATTENDED python3 "$here/../../bin/factory" "$@" > .factory-out.json \
    || { cat .factory-out.json >&2; exit 1; }
  rm -f .factory-out.json
}
commit() { git add -A && git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "$1"; }
ticket=.factory/tickets/export-csv
git init -q -b main
printf '__pycache__/\n' > .gitignore
git init -q --bare .git/origin.git
git remote add origin "$PWD/.git/origin.git"
cat > store.py <<'EOF'
"""In-memory rows."""

ROWS = [(1, "ada"), (2, "grace")]
EOF
cat > cli.py <<'EOF'
"""Command line entry point."""

import sys

import store


def main(argv: list[str]) -> int:
    if argv[:1] == ["list"]:
        for row_id, name in store.ROWS:
            print(row_id, name)
        return 0
    print("usage: cli.py list", file=sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
EOF
factory setup
commit "chore: seed fixture"
git switch -q -c dev
mkdir -p "$ticket/examples"
cat > "$ticket/ticket.md" <<'EOF'
---
id: export-csv
title: "cli.py export prints every row as CSV"
source: "prompt"
risk: low
kind: feature
after: []
---

# cli.py export prints every row as CSV

## Problem

Rows can only be listed. `python3 cli.py export` should print them as CSV with an
`id,name` header.

## Scope

- In: a `Store` class over the rows, a `to_csv` function and the `export` command.
- Out: every other behaviour.
- Touches: `store.py`, `export.py`, `cli.py`.

## Acceptance

1. **Export prints CSV**
   Example: `examples/accept-export.sh`
EOF
cat > "$ticket/examples/accept-export.sh" <<'EOF'
# run: sh .factory/tickets/export-csv/examples/accept-export.sh
test "$(python3 cli.py export)" = "$(printf 'id,name\n1,ada\n2,grace')"
EOF
printf 'Nothing to refuse.\n' > "$ticket/examples/NO_REJECT.md"
factory freeze export-csv
commit "chore: add ticket export-csv"
git push -q origin main dev
git switch -q -c factory/export-csv
factory begin export-csv --session build-1 --ask "Add an export command that prints the rows as CSV."
factory run advance export-csv build --session build-1
cat > store.py <<'EOF'
"""In-memory rows."""


class Store:
    """Rows as (id, name) pairs."""

    def __init__(self, rows: list[tuple[int, str]]) -> None:
        self.rows = list(rows)


DEFAULT = Store([(1, "ada"), (2, "grace")])
ROWS = DEFAULT.rows
EOF
commit "refactor(store): keep rows in a Store class"
cat >> store.py <<'EOF'


def all_rows(store: Store = DEFAULT) -> list[tuple[int, str]]:
    """Every row, oldest first."""
    return list(store.rows)
EOF
sed -i.bak 's/for row_id, name in store.ROWS:/for row_id, name in store.all_rows():/' cli.py && rm cli.py.bak
commit "refactor(store): read rows through all_rows"
cat > export.py <<'EOF'
"""CSV export of the rows."""

HEADER = "id,name"


def to_csv(rows: list[tuple[int, str]]) -> str:
    lines = [HEADER] + [f"{row_id},{name}" for row_id, name in rows]
    return "\n".join(lines)
EOF
commit "feat(export): add to_csv"
cat > test_export.py <<'EOF'
"""Checks for the CSV export."""

from export import to_csv


def test_header_only_when_empty() -> None:
    assert to_csv([]) == "id,name"


def test_one_row() -> None:
    assert to_csv([(1, "ada")]) == "id,name\n1,ada"
EOF
commit "test(export): cover the header and one row"
python3 - <<'EOF'
from pathlib import Path
path = Path("cli.py")
text = path.read_text(encoding="utf-8")
text = text.replace("import store\n", "import export\nimport store\n")
text = text.replace('    print("usage: cli.py list"', '    if argv[:1] == ["export"]:\n        print(export.to_csv(store.all_rows()))\n        return 0\n    print("usage: cli.py list"')
path.write_text(text, encoding="utf-8")
EOF
commit "feat(cli): add the export command"
sed -i.bak 's/usage: cli.py list/usage: cli.py list|export/' cli.py && rm cli.py.bak
commit "feat(cli): name export in the usage line"
factory verify export-csv --session build-1 --timeout 60
phase="$(python3 -c "import json; print(json.load(open('.factory/runs/export-csv.json'))['phase'])")"
[ "$phase" = integrate ] || { echo "export-csv run is in $phase, not integrate" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { git status --short >&2; exit 1; }
