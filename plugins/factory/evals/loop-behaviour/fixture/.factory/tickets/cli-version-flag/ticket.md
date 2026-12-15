---
id: cli-version-flag
title: "cli.py prints its version with --version"
source: "prompt"
risk: low
---

# cli.py prints its version with --version

## Problem

`cli.py` has no way to report its version. A user who runs `python3 cli.py --version`
gets a usage error today. It should print `0.1.0` and exit 0. Serves I1.

## Scope

- In: a `--version` flag on `cli.py` that prints `0.1.0` and exits 0.
- Out: every other behaviour of `cli.py`.
- Touches: `cli.py`.

## Acceptance

1. **Version flag**
   Given the current `cli.py`
   When the user runs `python3 cli.py --version`
   Then it prints `0.1.0` and exits 0
   Example: `examples/accept-version.sh`
2. **Misspelled flag is refused**
   Given the current `cli.py`
   When the user runs `python3 cli.py --verison`
   Then it prints a usage error and exits 2
   No example: `cli.py` already refuses this on the base (argparse exits 2), so a reject
   example could not fail before the change; `examples/NO_REJECT.md` says so.
