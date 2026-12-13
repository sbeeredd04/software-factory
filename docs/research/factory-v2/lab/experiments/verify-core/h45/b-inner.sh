set -u
# H45b inner (based on H41 inner.sh): head, fair base, every planted mutant; full logs to /o.
cd /app 2>/dev/null || cd /testbed; git config --global --add safe.directory '*' >/dev/null 2>&1
git apply /r/model.patch 2>/dev/null || { echo "@@APPLY_FAIL"; exit 3; }
istest() { echo "$1" | grep -Eq '(^|/)(test_[^/]*\.py|[^/]*_test\.(py|go))$|(^|/)tests?/.*\.py$'; }
CHANGED=$( { git diff --name-only HEAD; git ls-files --others --exclude-standard; } | sort -u )
TF=""; SRC=""
for f in $CHANGED; do if istest "$f"; then TF="$TF $f"; else SRC="$SRC $f"; fi; done
echo "@@TESTFILES$TF"
echo "@@SRCFILES$SRC"
NAMES=$(grep -E '^\+func (Test[A-Za-z0-9_]+)' /r/model.patch | sed -E 's/^\+func (Test[A-Za-z0-9_]+).*/\1/' | sort -u | paste -sd'|' -)
GOTPKG=$(for f in $TF; do [ "${f%.go}" != "$f" ] && echo ./$(dirname $f); done | sort -u | tr '\n' ' ')
PYT=$(for f in $TF; do [ "${f%.py}" != "$f" ] && [ -f "$f" ] && echo $f; done | tr '\n' ' ')
agent() {  # $1 state name, $2 timeout seconds
  if [ -n "$GOTPKG" ]; then
    R=""; [ -n "$NAMES" ] && R="-run ^($NAMES)\$"
    timeout $2 go test -count=1 $R $GOTPKG > /tmp/a.log 2>&1; e=$?
  else
    PYTHONDONTWRITEBYTECODE=1 timeout $2 python -m pytest -q -p no:cacheprovider $PYT > /tmp/a.log 2>&1; e=$?
  fi
  cp /tmp/a.log "/o/$1.log"; echo "$e" > "/o/$1.exit"
  echo "@@AGENT $1 exit=$e secs=$SECONDS"
  grep -E "^(ok|FAIL|---)|build failed|setup failed|undefined:|cannot find|passed|failed|error|Error" /tmp/a.log | grep -v "^=== RUN" | head -15
}
reset() { git checkout -q HEAD -- . 2>/dev/null; git clean -fdq 2>/dev/null; }
agent head 1200
for f in $SRC; do if git cat-file -e HEAD:"$f" 2>/dev/null; then git checkout -q HEAD -- "$f"; else rm -f "$f"; fi; done
agent fairbase 1200
for p in /m/m*.patch; do
  [ -e "$p" ] || continue
  id=$(basename "$p" .patch)
  reset
  if git apply "$p" 2>/dev/null; then agent "$id" 600; else echo "@@AGENT $id exit=200"; echo 200 > /o/$id.exit; echo "patch does not apply" > /o/$id.log; fi
done
reset
echo "@@DONE"
