#!/usr/bin/env bash
# The verification gate for this repository. Run it before handing off any change:
#   bash scripts/check.sh
# Each step runs even when an earlier one fails; the summary lists every result and the
# script exits non-zero when any step failed. Python 3.11+ and pytest are the only needs.
# The doc check is the one that guards a move of the research notes: links and paths
# resolve, done rows cite artifacts, name lists match the tree and the CLI, line budgets
# hold, and version pins live in docs/factory-v2/VERSIONS.md.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PASSED=""
FAILED=""

step() {
    local name="$1"
    shift
    echo "==> ${name}"
    if "$@"; then
        PASSED="${PASSED}  pass  ${name}"$'\n'
    else
        FAILED="${FAILED}  FAIL  ${name}"$'\n'
    fi
}

run_tests() {
    python3 -m pytest -q -p no:cacheprovider
}

lint_skills() {
    local status=0 plugin
    for plugin in plugins/*/; do
        python3 scripts/skill_lint.py "${plugin%/}" || status=1
    done
    return "$status"
}

module_check() {
    local out
    out="$(python3 plugins/factory/bin/factory module check --root "$ROOT")" || {
        echo "$out"
        return 1
    }
    echo "$out"
    printf '%s' "$out" | python3 -c '
import json, sys
data = json.load(sys.stdin)
sys.exit(0 if data.get("ok") is True and not data.get("problems") else 1)
'
}

json_valid() {
    python3 - plugins .claude-plugin <<'PY'
import json
import sys
from pathlib import Path

bad = 0
for top in sys.argv[1:]:
    for path in sorted(Path(top).rglob("*.json")):
        try:
            json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
            print(f"invalid JSON: {path}: {exc}")
            bad += 1
sys.exit(1 if bad else 0)
PY
}

no_home_paths() {
    git ls-files -z --cached --others --exclude-standard | python3 -c '
import re
import sys
from pathlib import Path

pattern = re.compile(r"/(?:Users|home)/[A-Za-z0-9._-]+")
hits = 0
for name in sys.stdin.buffer.read().decode("utf-8").split("\0"):
    path = Path(name)
    if not name or not path.is_file():
        continue
    try:
        text = path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        continue
    for number, line in enumerate(text.splitlines(), 1):
        if pattern.search(line):
            print(f"home path: {name}:{number}")
            hits += 1
sys.exit(1 if hits else 0)
'
}

doc_check() {
    python3 scripts/doc_check.py
}

# The regression set (T1) and the append-only ledger check (A3) against the base the
# change targets. CI sets FACTORY_BASE_REF; locally it defaults to origin/dev. The check
# compares with the merge base, so a branch behind its base is not refused for tickets
# the base shipped later; an unresolvable ref still reaches ledger-check and exits 2.
factory_gate() {
    local status=0 ref base
    ref="${FACTORY_BASE_REF:-origin/dev}"
    base="$(git merge-base HEAD "$ref" 2>/dev/null)" || base="$ref"
    python3 plugins/factory/bin/factory regress || status=1
    python3 plugins/factory/bin/factory ledger-check --base "$base" || status=1
    return "$status"
}

step "doc checks (links, names, budgets, pins, done rows)" doc_check
step "pytest" run_tests
step "skill lint (every plugin)" lint_skills
step "factory module check" module_check
step "factory gate (regression set, append-only ledger)" factory_gate
step "JSON validity (plugins/, .claude-plugin/)" json_valid
step "no home-directory paths in tracked files" no_home_paths

echo
echo "Summary"
printf '%s' "$PASSED"
printf '%s' "$FAILED"

if [ -n "$FAILED" ]; then
    exit 1
fi
echo "All checks passed."
