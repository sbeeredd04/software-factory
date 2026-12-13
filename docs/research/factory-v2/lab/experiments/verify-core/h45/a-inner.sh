#!/bin/bash
# H45a inner: copy, install deps (untimed), factory setup, timed profile prove, instrument check.
# Args: lang pkg. Mounts: /src (repo archive, ro), /f (factory snapshot, ro), /opt/go (ro), /out (rw).
set -u
LANGX=$1; PKG=$2
W=$HOME/w; mkdir -p $HOME; cp -r /src $W; cd $W
git init -q -b main; git config --global user.email h45@example.com; git config --global user.name h45
git config --global --add safe.directory '*'
git add -A >/dev/null; git commit -qm init
echo "@@STEP install $(date -u +%T)"
case $LANGX in
  python)
    python3 -m venv --without-pip .venv && export PATH=$W/.venv/bin:$PATH
    python -c "import urllib.request; urllib.request.urlretrieve('https://bootstrap.pypa.io/get-pip.py', '/tmp/get-pip.py')" && python /tmp/get-pip.py -q >/out/install.log 2>&1
    EXTRAS=$(python - <<'EOF'
import tomllib
d = tomllib.load(open("pyproject.toml", "rb")) if __import__("os").path.exists("pyproject.toml") else {}
ex = (d.get("project") or {}).get("optional-dependencies") or {}
print(",".join(k for k in ex if k in ("test", "tests", "testing", "dev")))
EOF
)
    DGROUPS=$(python - <<'EOF'
import tomllib, os
d = tomllib.load(open("pyproject.toml", "rb")) if os.path.exists("pyproject.toml") else {}
print(" ".join("--group " + k for k in (d.get("dependency-groups") or {}) if k in ("test", "tests", "testing", "dev")))
EOF
)
    REQS=""; for r in requirements-dev.txt requirements-test.txt test-requirements.txt requirements/*.txt tests/requirements*.txt; do [ -f "$r" ] && REQS="$REQS -r $r"; done
    T=.; [ -n "$EXTRAS" ] && T=".[$EXTRAS]"
    echo "@@INSTALL extras=$EXTRAS groups=$DGROUPS reqs=$REQS"
    pip install -q -e "$T" $DGROUPS $REQS pytest >>/out/install.log 2>&1; echo "@@INSTALL_EXIT $?";;
  js)
    if [ -f package-lock.json ] || [ -f npm-shrinkwrap.json ]; then npm ci --no-audit --no-fund >/out/install.log 2>&1; else npm install --no-audit --no-fund >/out/install.log 2>&1; fi; echo "@@INSTALL_EXIT $?";;
  go)
    export PATH=/opt/go/bin:$PATH GOPATH=$HOME/gopath GOTOOLCHAIN=local; go version; go mod download >/out/install.log 2>&1; echo "@@INSTALL_EXIT $?";;
  rust)
    rustc --version; cargo --version; cargo fetch >>/out/install.log 2>&1; echo "@@INSTALL_EXIT $?";;
esac
F="python3 /f/plugins/factory/bin/factory --project $W"
$F setup >/out/setup.json 2>&1; echo "@@SETUP_EXIT $?"
$F diagnose >/out/diagnose.json 2>&1
echo "@@STEP prove $(date -u +%T)"
s=$(date +%s.%N); $F profile prove >/out/prove.json 2>/out/prove.err; e=$?; t=$(date +%s.%N)
echo "@@PROVE exit=$e secs=$(python3 -c "print(round($t-$s,1))")"
cp -r .factory/profile /out/profile 2>/dev/null
if [ "$LANGX" = python ]; then
  git worktree add -q --detach /tmp/wt HEAD; ( cd /tmp/wt && echo "@@PKGFILE $(python -c "import $PKG; print($PKG.__file__)" 2>&1 | tail -1)" ); git worktree remove --force /tmp/wt
  where=$( cd /tmp && git -C $W worktree add -q --detach /tmp/wt2 HEAD && cd /tmp/wt2 && python -c "import $PKG; print($PKG.__file__)" 2>&1 | tail -1; git -C $W worktree remove --force /tmp/wt2 )
  case "$where" in /tmp/wt2/*) echo "@@ARM2 skip (inside worktree)";; *)
    R=.; [ -d src ] && R=src
    echo "@@STEP prove2 PYTHONPATH=$R $(date -u +%T)"
    s=$(date +%s.%N); PYTHONPATH=$R $F profile prove >/out/prove2.json 2>/out/prove2.err; e=$?; t=$(date +%s.%N)
    echo "@@PROVE2 exit=$e secs=$(python3 -c "print(round($t-$s,1))")";;
  esac
fi
echo "@@DONE"
