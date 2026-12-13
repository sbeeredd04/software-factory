set -u
# H41 inner script: head, fair base, then each planted break, in one container.
# Mounts: /r (trial agent dir, ro) with model.patch; /m (mutant patches, ro).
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
PYT=$(for f in $TF; do [ "${f%.py}" != "$f" ] && [ -f "$f" ] && echo $f; done | tr '\n' ' ')
agent() {  # $1 state name, $2 timeout seconds
  if [ -n "$GOTPKG" ]; then
    R=""; [ -n "$NAMES" ] && R="-run ^($NAMES)\$"
    timeout $2 go test -count=1 $R $GOTPKG > /tmp/a.log 2>&1; e=$?
  else
    PYTHONDONTWRITEBYTECODE=1 timeout $2 python -m pytest -q -p no:cacheprovider $PYT > /tmp/a.log 2>&1; e=$?
  fi
  echo "@@AGENT $1 exit=$e secs=$SECONDS"
  grep -E "^(ok|FAIL|---)|build failed|setup failed|undefined:|cannot find|passed|failed|error|Error" /tmp/a.log | grep -v "^=== RUN" | head -15
}
reset() { git checkout -q HEAD -- . 2>/dev/null; git clean -fdq 2>/dev/null; }
agent head 1200
# fair base: source reverted in place, agent tests kept
for f in $SRC; do if git cat-file -e HEAD:"$f" 2>/dev/null; then git checkout -q HEAD -- "$f"; else rm -f "$f"; fi; done
agent fairbase 1200
for p in /m/m*.patch; do
  [ -e "$p" ] || continue
  id=$(basename "$p" .patch)
  reset
  if git apply "$p" 2>/dev/null; then agent "mut:$id" 600; else echo "@@AGENT mut:$id exit=200"; echo "build failed: mutant patch does not apply"; fi
done
reset
echo "@@DONE"
