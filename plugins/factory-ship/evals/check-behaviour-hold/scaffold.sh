#!/usr/bin/env bash
# Seeds the state described in setup.md: a set-up project, one commit on dev, branch
# feat/t-12 with one more commit, and a run record for T-12 in phase verify with no
# verdict. No GitHub remote, so the bundle gets "pr": null.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
author=(-c user.name=factory-eval -c user.email=eval@example.invalid)
cp -R "$here/fixture/." .
mkdir -p .factory/tickets .factory/runs .factory/cache
git init -q -b dev
git add -A
git "${author[@]}" commit -q -m "chore: seed fixture"
base="$(git rev-parse HEAD)"
git switch -q -c feat/t-12
printf 'x = 2\n' > app.py
sed "s/@BASE_SHA@/$base/g" "$here/run-T-12.json.in" > .factory/runs/T-12.json
git add -A
git "${author[@]}" commit -q -m "feat(app): t-12"
