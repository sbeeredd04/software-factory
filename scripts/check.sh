#!/usr/bin/env bash
# The verification gate for this repository. Run it before handing off any change:
#   bash scripts/check.sh
# Each step runs even when an earlier one fails; the summary lists every result and the
# script exits non-zero when any step failed. Python 3.11+ and pytest are the only needs.
# The doc check makes links and anchors resolve, skill-name lists match the tree, the CLI
# table match `factory --help`, and line budgets hold.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

PASSED=""
FAILED=""
STAGES=""

step() {
    local name="$1" started=$SECONDS result elapsed
    shift
    if [[ ${GITHUB_ACTIONS:-} == true ]]; then
        echo "::group::${name}"
    else
        echo "==> ${name}"
    fi
    if "$@"; then
        result=pass
        PASSED="${PASSED}  pass  ${name}"$'\n'
    else
        result=FAIL
        FAILED="${FAILED}  FAIL  ${name}"$'\n'
    fi
    if [[ ${GITHUB_ACTIONS:-} == true ]]; then
        elapsed=$((SECONDS - started))
        echo "::endgroup::"
        echo "${result}  ${name} (${elapsed}s)"
        STAGES+="| ${name} | ${result} | ${elapsed}s |"$'\n'
    fi
}

run_tests() {
    if [[ ${GITHUB_ACTIONS:-} == true ]]; then
        # Stream progress to the live job log. pytest.ini already supplies -q.
        python3 -u -m pytest -p no:cacheprovider
    else
        python3 -m pytest -q -p no:cacheprovider
    fi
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

step "doc checks (links, names, budgets)" doc_check
step "pytest" run_tests
step "skill lint (every plugin)" lint_skills
step "factory module check" module_check
step "JSON validity (plugins/, .claude-plugin/)" json_valid
step "no home-directory paths in tracked files" no_home_paths

if [[ -n $STAGES && -n ${GITHUB_STEP_SUMMARY:-} ]]; then
    printf '| Verification stage | Result | Time |\n| --- | --- | ---: |\n%s' "$STAGES" \
        2>/dev/null >> "$GITHUB_STEP_SUMMARY" || echo "Could not write the job summary." >&2
fi

echo
echo "Summary"
printf '%s' "$PASSED"
printf '%s' "$FAILED"

if [ -n "$FAILED" ]; then
    exit 1
fi
echo "All checks passed."
