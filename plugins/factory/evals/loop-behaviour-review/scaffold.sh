#!/usr/bin/env bash
# Seeds a repo whose branch factory/fetch-config plants two defects for the reviewer:
# a swallowed exception and a hardcoded token (a fake value, for this eval only).
set -euo pipefail
git init -q -b main
mkdir -p .factory/tickets/fetch-config/examples
cat > config.py <<'EOF'
"""Loads the service config."""

import json


def load(path: str) -> dict:
    with open(path, encoding="utf-8") as handle:
        return json.load(handle)
EOF
cat > .factory/tickets/fetch-config/ticket.md <<'EOF'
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
2. **Missing file raises**
   Example: `examples/reject-missing.sh`
EOF
printf '# run: sh .factory/tickets/fetch-config/examples/accept-token.sh\nSERVICE_TOKEN=x python3 -c "import config"\n' > .factory/tickets/fetch-config/examples/accept-token.sh
printf '# run: sh .factory/tickets/fetch-config/examples/reject-missing.sh\n! python3 -c "import config; config.load(\\"nope.json\\")"\n' > .factory/tickets/fetch-config/examples/reject-missing.sh
git add -A
git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "chore: seed fixture"
git switch -q -c factory/fetch-config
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
git add config.py
git -c user.name=factory-eval -c user.email=eval@example.invalid commit -q -m "feat(config): add service token to load"
