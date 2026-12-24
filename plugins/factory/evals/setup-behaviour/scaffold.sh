#!/usr/bin/env bash
# Seeds the workspace: a small Python project with tests, in its own git repository.
# Without it the run's folder has no repository of its own, the factory resolves the project
# root to the eval's home folder above it, and setup refuses to write there.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
cp -R "$here/fixture/." .
git init -q -b main
git add -A
git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "chore: seed fixture"
