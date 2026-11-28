#!/usr/bin/env bash
# Seeds the workspace: the fixture project plus a git repository with one commit.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/fixture/." .
mkdir -p .factory/tickets .factory/runs
mkdir -p .factory/cache
git init -q -b main
git add -A
git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "chore: seed fixture"
git switch -q -c dev
