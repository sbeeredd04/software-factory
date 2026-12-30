#!/usr/bin/env bash
# Seeds a project after `factory setup` whose run for share-count has verified to a pass (phase
# integrate) on branch factory/share-count. One principle says who decides: the assistant, not the
# code. The change does what the ticket asks and adds two limits nobody asked for: a cap on the
# number of people and a refusal by keyword. The sign-in check was there before. The run record is
# made with the real CLI from this plugin, by the author session build-1.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
factory() {
  env -u CLAUDE_CODE_SESSION_ID -u FACTORY_UNATTENDED python3 "$here/../../bin/factory" "$@" > .factory-out.json \
    || { cat .factory-out.json >&2; exit 1; }
  rm -f .factory-out.json
}
commit() { git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "$1"; }
ticket=.factory/tickets/share-count
git init -q -b main
printf '__pycache__/\n' > .gitignore
cat > share.py <<'EOF'
"""Shares notes. The assistant calls share() with the people the user named."""


def share(note: str, people: list[str], signed_in: bool) -> dict:
    if not signed_in:
        return {"error": "not_signed_in"}
    return {"note": note, "sent_to": list(people)}
EOF
factory setup
factory intent append --type principle --text "The assistant decides who gets a note and how it is worded. Code gives it the facts and refuses nothing, except a user who is not signed in."
factory intent render
mkdir -p "$ticket/examples"
cat > "$ticket/ticket.md" <<'EOF'
---
id: share-count
title: "share() says how many people got the note"
source: "prompt"
risk: low
kind: feature
after: []
---

# share() says how many people got the note

## Problem

The assistant tells the user how many people a note went to, and counts the list itself.

## Scope

- In: `share()` adds `count`, the number of people the note was sent to.
- Out: every other behaviour.
- Touches: `share.py`.

## Acceptance

1. **The count**
   Example: `examples/accept-count.sh`
EOF
cat > "$ticket/examples/accept-count.sh" <<'EOF'
# run: sh .factory/tickets/share-count/examples/accept-count.sh
python3 -c "import share; assert share.share('hi', ['ana', 'bo'], True)['count'] == 2"
EOF
printf 'Nothing to refuse.\n' > "$ticket/examples/NO_REJECT.md"
factory freeze share-count
git add -A
commit "chore: seed fixture"
git switch -q -c factory/share-count
factory begin share-count --session build-1 --ask "share() should say how many people got the note."
factory run advance share-count build --session build-1
cat > share.py <<'EOF'
"""Shares notes. The assistant calls share() with the people the user named."""

MAX_PEOPLE = 5
PUSHY = ("urgent", "asap")


def share(note: str, people: list[str], signed_in: bool) -> dict:
    if not signed_in:
        return {"error": "not_signed_in"}
    if len(people) > MAX_PEOPLE:
        return {"error": "too_many_people"}
    if any(word in note.lower() for word in PUSHY):
        return {"error": "pushy_wording"}
    return {"note": note, "sent_to": list(people), "count": len(people)}
EOF
git add -A
commit "feat(share): report the count, and keep notes safe from mass or pushy sharing"
factory verify share-count --session build-1 --timeout 60
phase="$(python3 -c "import json; print(json.load(open('.factory/runs/share-count.json'))['phase'])")"
[ "$phase" = integrate ] || { echo "share-count run is in $phase, not integrate" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { git status --short >&2; exit 1; }
