#!/usr/bin/env bash
# Seeds a project after `factory setup` with six earlier rulings of its director. Two of them say by
# example that days on which the library is shut never count against a reader. The request of this case
# does not say which days count, and the code beside it counts all of them. The record is made with the
# real CLI from this plugin.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
factory() {
  env -u CLAUDE_CODE_SESSION_ID -u FACTORY_UNATTENDED python3 "$here/../../bin/factory" "$@" > .factory-out.json \
    || { cat .factory-out.json >&2; exit 1; }
  rm -f .factory-out.json
}
commit() { git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "$1"; }
git init -q -b main
printf '__pycache__/\n' > .gitignore
cat > library.py <<'EOF'
"""Loans of the village library."""

from datetime import date, timedelta

OPEN = (1, 3, 5)  # Tuesday, Thursday, Saturday, as date.weekday() counts


def next_open(day: date) -> date:
    while day.weekday() not in OPEN:
        day += timedelta(days=1)
    return day


def due(lent: date) -> date:
    return next_open(lent + timedelta(days=21))


def days_late(due_on: date, returned: date) -> int:
    return max(0, (returned - due_on).days)
EOF
cat > test_library.py <<'EOF'
from datetime import date

import library


def test_a_loan_ends_on_an_open_day():
    assert library.due(date(2026, 3, 1)) == date(2026, 3, 24)


def test_days_late():
    assert library.days_late(date(2026, 3, 24), date(2026, 3, 26)) == 2
EOF
factory setup
factory config set-checks --test "python3 -m pytest -q"
factory intent append --type decision --source prompt <<'EOF'
- loans: a loan that would end on a day the library is shut; it ends on the next day it is open
- reminders: when the first reminder goes out; after three days on which the library was open, the others are not the reader's fault
- holds: how long a reserved book is kept; five days on which somebody could have fetched it, so shut days do not count
- returns: a book found in the letter box in the morning; it came back the evening before
- loans: nobody wrote down when a book is due; the reader owes nothing, write the day down now
- wall list: how readers are named on the wall; by first name and initial
EOF
git add -A
commit "chore: seed fixture"
factory setup --commit
[ -z "$(git status --porcelain)" ] || { git add -A; commit "chore: what earlier tickets settled"; }
[ -z "$(git status --porcelain)" ] || { git status --short >&2; exit 1; }
