set -u
cd /app && git config --global --add safe.directory '*' >/dev/null 2>&1
git apply /r/model.patch 2>/dev/null || { echo "@@APPLY_FAIL"; exit 3; }
istest() { echo "$1" | grep -Eq '(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go))$|(^|/)tests?/.*\.py$'; }
CHANGED=$( { git diff --name-only HEAD; git ls-files --others --exclude-standard; } | sort -u )
TF=""; SRC=""
for f in $CHANGED; do if istest "$f"; then TF="$TF $f"; else SRC="$SRC $f"; fi; done
echo "@@TESTFILES$TF"
echo "@@SRCFILES$SRC"
NAMES=$(grep -E '^\+func (Test[A-Za-z0-9_]+)' /r/model.patch | sed -E 's/^\+func (Test[A-Za-z0-9_]+).*/\1/' | sort -u | paste -sd'|' -)
GOTPKG=$(for f in $TF; do [ "${f%.go}" != "$f" ] && echo ./$(dirname $f); done | sort -u | tr '\n' ' ')
GOSPKG=$(for f in $SRC; do [ "${f%.go}" != "$f" ] && echo ./$(dirname $f); done | sort -u | tr '\n' ' ')
PYT=$(for f in $TF; do [ "${f%.py}" != "$f" ] && [ -f "$f" ] && echo $f; done | tr '\n' ' ')
agent() {
  if [ -n "$GOTPKG" ]; then
    R=""; [ -n "$NAMES" ] && R="-run ^($NAMES)\$"
    timeout 1200 go test -count=1 $R $GOTPKG > /tmp/a_$1.log 2>&1; e=$?
  else
    PYTHONDONTWRITEBYTECODE=1 timeout 1200 python -m pytest -q -p no:cacheprovider $PYT > /tmp/a_$1.log 2>&1; e=$?
  fi
  echo "@@AGENT $1 exit=$e"
  grep -E "^(ok|FAIL|---)|build failed|setup failed|undefined:|cannot find|passed|failed|error|Error" /tmp/a_$1.log | grep -v "^=== RUN" | head -15
}
regress() {
  [ -z "$GOSPKG" ] && { echo "@@REGRESS $1 skipped"; return; }
  timeout 1500 go test -count=1 -v $GOSPKG > /tmp/r_$1.log 2>&1; e=$?
  echo "@@REGRESS $1 exit=$e pass=$(grep -c -- '--- PASS' /tmp/r_$1.log) fail=$(grep -c -- '--- FAIL' /tmp/r_$1.log)"
  grep -E -- '--- (PASS|FAIL): ' /tmp/r_$1.log | sed -E 's/^ *--- (PASS|FAIL): ([^ ]+).*/@@T $1 \1 \2/'
  grep -E "build failed|setup failed|cannot find package|undefined:" /tmp/r_$1.log | head -5
}
# A: full patch
agent head
# D: head source with original tests
for f in $TF; do if git cat-file -e HEAD:"$f" 2>/dev/null; then git show HEAD:"$f" > "$f"; else mv "$f" "/tmp/$(echo $f | tr / _).bak"; fi; done
regress headsrc
# restore agent tests
git checkout -q HEAD -- . 2>/dev/null; git clean -fdq 2>/dev/null; git apply /r/model.patch 2>/dev/null
# B: fair base (source reverted, agent tests kept)
for f in $SRC; do if git cat-file -e HEAD:"$f" 2>/dev/null; then git checkout -q HEAD -- "$f"; else rm -f "$f"; fi; done
agent fairbase
# C: pure base
git checkout -q HEAD -- . 2>/dev/null; git clean -fdq 2>/dev/null
regress base
echo "@@DONE"
