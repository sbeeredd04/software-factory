set -u
cd /app && git config --global --add safe.directory '*'
git apply /r/model.patch 2>/dev/null || { echo APPLY_FAIL; exit 3; }
for f in $(git diff --name-only HEAD); do case " $TESTFILES " in *" $f "*) ;; *) git checkout -q HEAD -- "$f";; esac; done
for f in $(git ls-files --others --exclude-standard); do case " $TESTFILES " in *" $f "*) ;; *) grep -q "b/$f" /r/model.patch && rm -f "$f";; esac; done
echo "fair base diff vs HEAD: $(git status --porcelain | tr '\n' ' ')"
( cd "/app/$SUB" && PYTHONDONTWRITEBYTECODE=1 timeout 1200 sh -c "$CMD" ) > /tmp/fair.log 2>&1; echo "== fair exit=$?"
grep -E "passing|failing|pending|Tests:|Test Suites:|TypeError|Cannot find|^ *[0-9]+\) " /tmp/fair.log | head -40
