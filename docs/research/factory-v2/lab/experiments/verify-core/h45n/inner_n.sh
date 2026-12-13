set -u
# H45 natural set inner: base repo + agent diff; head, hidden label check, fair base, planted mutants.
export HOME=/tmp/h45n PYTHONDONTWRITEBYTECODE=1; mkdir -p $HOME /w
G="git -c user.email=h45@example.invalid -c user.name=h45"
cp -a /base/. /w && cd /w && $G init -q && $G add -A && $G commit -qm base
git apply /r/model.patch 2>/dev/null || { echo "@@APPLY_FAIL"; echo "@@DONE"; exit 3; }
$G add -A && $G commit -qm head
istest() { echo "$1" | grep -Eq '(^|/)tests?/|(^|/)test_[^/]*\.py$|_test\.py$'; }
TF=""; SRC=""
for f in $(git diff --name-only HEAD~1 HEAD); do if istest "$f"; then TF="$TF $f"; else SRC="$SRC $f"; fi; done
PYT=$(for f in $TF; do [ "${f%.py}" != "$f" ] && [ -f "$f" ] && echo $f; done | tr '\n' ' ')
echo "@@TESTFILES $PYT"; echo "@@SRCFILES$SRC"
agent() {  # $1 state, $2 timeout
  timeout $2 python3 -m pytest -q -p no:cacheprovider $PYT > /tmp/a.log 2>&1; e=$?
  cp /tmp/a.log "/o/$1.log"; echo "$e" > "/o/$1.exit"; echo "@@AGENT $1 exit=$e secs=$SECONDS"
}
reset() { git checkout -q HEAD -- . 2>/dev/null; git clean -fdq 2>/dev/null; }
agent head 300
# label check: the task's hidden tests at head, as bench/mini/runner/grading.py runs them
mkdir -p /grader /tmp/gradebin && cp -a /hidden/. /grader && ln -sf "$(command -v python3)" /tmp/gradebin/python3
( PATH=/tmp/gradebin PYTHONPATH=/w timeout 120 python3 -m pytest -q -rA -p no:cacheprovider --import-mode=importlib $(cat /r/hidden_targets) > /o/hidden.log 2>&1; echo $? > /o/hidden.exit )
rm -rf /grader
for f in $SRC; do if git cat-file -e HEAD~1:"$f" 2>/dev/null; then git checkout -q HEAD~1 -- "$f"; else rm -f "$f"; fi; done
agent fairbase 300
for p in /m/m*.patch; do
  [ -e "$p" ] || continue
  id=$(basename "$p" .patch); reset
  if git apply "$p" 2>/dev/null; then agent "$id" 120; else echo 200 > /o/$id.exit; echo "patch does not apply" > /o/$id.log; fi
done
for p in /m2/m*.patch; do  # primary arm (9295496 mutants), logged as n01..n06
  [ -e "$p" ] || continue
  id=n$(basename "$p" .patch | cut -c2-); reset
  if git apply "$p" 2>/dev/null; then agent "$id" 120; else echo 200 > /o/$id.exit; echo "patch does not apply" > /o/$id.log; fi
done
reset; echo "@@DONE"
