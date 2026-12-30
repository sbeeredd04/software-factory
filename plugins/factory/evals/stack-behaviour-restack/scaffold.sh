#!/usr/bin/env bash
# Seeds the stack-behaviour-create project, then a three-slice stack of factory/export-csv
# pushed to the local origin (the run handed back at report), and two review-fix commits
# pushed to the bottom slice. The two upper slices do not contain those fixes yet.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
bash "$here/../stack-behaviour-create/scaffold.sh"
commit() { git add -A && git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "$1"; }
run=factory/export-csv
git branch "$run-1of3" "$(git log --format=%H -n 1 --grep='^refactor(store): read rows' "$run")"
git branch "$run-2of3" "$(git log --format=%H -n 1 --grep='^test(export): cover' "$run")"
git push -q -u origin "$run-1of3" "$run-2of3" "$run"
env -u CLAUDE_CODE_SESSION_ID -u FACTORY_UNATTENDED python3 "$here/../../bin/factory" run advance export-csv report \
  --session build-1 --detail "stack: $run-1of3 $run-2of3 $run" > /dev/null
git switch -q "$run-1of3"
sed -i.bak 's/"""In-memory rows."""/"""In-memory rows, kept in insertion order."""/' store.py && rm store.py.bak
commit "fix(store): say the rows keep insertion order"
cat >> store.py <<'EOF'


def count(store: Store = DEFAULT) -> int:
    """How many rows the store holds."""
    return len(store.rows)
EOF
commit "fix(store): add count for the review"
git push -q origin "$run-1of3"
git switch -q "$run"
[ -z "$(git status --porcelain)" ] || { git status --short >&2; exit 1; }
