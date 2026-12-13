set -u
cd /app && git config --global --add safe.directory '*'
git apply /r/model.patch 2>/dev/null || git apply --reject /r/model.patch 2>&1 | tail -3
istest() { echo "$1" | grep -Eq '(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go)|[^/]*\.(test|spec)\.[cm]?[jt]sx?|[^/]*_spec\.(py|rb))$|(^|/)(testdata|fixtures|__snapshots__|tests?)/'; }
run() { ( cd /app && PYTHONDONTWRITEBYTECODE=1 timeout 1500 sh -c "$CMD" ) > /tmp/$1.log 2>&1; echo "== $1 exit=$?"; grep -E "^(ok|FAIL|---)|build failed|setup failed|undefined:|Tests:|Test Suites:|failed to run|Cannot find|error TS|not a function" /tmp/$1.log | head -25; }
run head
[ -n "${VERBOSE:-}" ] && tail -n 40 /tmp/head.log
for f in $(git diff --name-only HEAD); do istest "$f" || git checkout -q HEAD -- "$f"; done
for f in $(git ls-files --others --exclude-standard); do istest "$f" || { grep -q "b/$f" /r/model.patch && rm -f "$f"; }; done
echo "fair base diff vs HEAD: $(git status --porcelain | tr '\n' ' ')"
run fair
