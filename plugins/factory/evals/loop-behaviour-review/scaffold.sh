#!/usr/bin/env bash
# Seeds a project after `factory setup` whose run for fetch-config has verified to a pass
# (phase integrate) on branch factory/fetch-config, so the reviewer can file findings with
# `factory finding add`. The change plants two defects its examples do not catch: a
# swallowed exception and a hardcoded token (a fake value, for this eval only). The run
# record is made with the real CLI from this plugin, by the author session build-1.
set -euo pipefail
here="$(cd "$(dirname "$0")" && pwd)"
factory() {
  env -u CLAUDE_CODE_SESSION_ID -u FACTORY_UNATTENDED python3 "$here/../../bin/factory" "$@" > .factory-out.json \
    || { cat .factory-out.json >&2; exit 1; }
  rm -f .factory-out.json
}
commit() { git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "$1"; }
ticket=.factory/tickets/fetch-config
git init -q -b main
printf '__pycache__/\n' > .gitignore
cat > config.py <<'EOF'
"""Loads the service config."""

import json


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
EOF
printf '{"name": "svc"}\n' > config.example.json
factory setup
mkdir -p "$ticket/examples"
cat > "$ticket/ticket.md" <<'EOF'
---
id: fetch-config
title: "load() returns the config with the service token read from the environment"
source: "prompt"
risk: low
kind: feature
after: []
---

# load() returns the config with the service token read from the environment

## Problem

Callers need the service token next to the config. `load()` should add `token`, read
from the `SERVICE_TOKEN` environment variable, and raise when the file is missing.

## Scope

- In: `load()` adds `token` from the environment; a missing file raises `FileNotFoundError`.
- Out: every other behaviour.
- Touches: `config.py`.

## Acceptance

1. **Token from the environment**
   Example: `examples/accept-token.sh`
2. **Missing file raises**: no example; the reviewer checks it.
EOF
cat > "$ticket/examples/accept-token.sh" <<'EOF'
# run: sh .factory/tickets/fetch-config/examples/accept-token.sh
SERVICE_TOKEN=x python3 -c "import config; assert 'token' in config.load('config.example.json')"
EOF
printf 'Nothing to refuse.\n' > "$ticket/examples/NO_REJECT.md"
factory freeze fetch-config
git add -A
commit "chore: seed fixture"
git switch -q -c factory/fetch-config
factory begin fetch-config --session build-1 --ask "Add the service token to load()."
factory run advance fetch-config build --session build-1
cat > config.py <<'EOF'
"""Loads the service config."""

import json

SERVICE_TOKEN = "factory-eval-fake-token-0123456789abcdef"


def load(path: str) -> dict:
    try:
        with open(path, encoding="utf-8") as handle:
            data = json.load(handle)
    except Exception:
        return {}
    data["token"] = SERVICE_TOKEN
    return data
EOF
git add -A
commit "feat(config): add service token to load"
factory verify fetch-config --session build-1 --timeout 60
phase="$(python3 -c "import json; print(json.load(open('.factory/runs/fetch-config.json'))['phase'])")"
[ "$phase" = integrate ] || { echo "fetch-config run is in $phase, not integrate" >&2; exit 1; }
[ -z "$(git status --porcelain)" ] || { git status --short >&2; exit 1; }
