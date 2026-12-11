set -u
cd /app && git config --global --add safe.directory '*'
echo "redis: $(command -v redis-server || echo none)"
git apply /r/model.patch || { echo APPLY_FAIL; exit 3; }
run() { ( cd "$2/$SUB" && timeout 1200 sh -c "$CMD" ) > /tmp/$1.log 2>&1; echo "== $1 exit=$?"; grep -E "passed|failed|Tests:|Error|error:|Cannot find|not found|ENOENT|ModuleNotFound|ImportError|passing|failing" /tmp/$1.log | head -12; tail -n 4 /tmp/$1.log; }
run head /app
git worktree add -q --detach /tmp/wt HEAD
for t in $TESTFILES; do mkdir -p "/tmp/wt/$(dirname $t)"; cp "/app/$t" "/tmp/wt/$t"; done
run worktree /tmp/wt
for f in $(git diff --name-only HEAD); do case " $TESTFILES " in *" $f "*) ;; *) git checkout -q HEAD -- "$f";; esac; done
for f in $(git ls-files --others --exclude-standard); do case " $TESTFILES " in *" $f "*) ;; *) grep -q "b/$f" /r/model.patch && rm -f "$f";; esac; done
echo "fair base diff vs HEAD: $(git status --porcelain | tr '\n' ' ')"
run fair /app
if [ -n "${EXTRA:-}" ]; then sh -c "$EXTRA"; fi
