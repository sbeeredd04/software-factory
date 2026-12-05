#!/usr/bin/env bash
# Seeds the workspace: the fixture code plus a git repository with one commit.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/fixture/." .
git init -q -b main
git add -A
git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "chore: seed fixture"
