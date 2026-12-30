---
id: sum-skips-first
title: "cli.py adds every number it is given"
source: "prompt"
risk: low
kind: bug
after: []
---

# cli.py adds every number it is given

## Problem

`python3 cli.py 2 3 4` prints `7` instead of `9`: the sum skips the first number.
Reproduce: run `python3 cli.py 2 3 4`; it prints `7`; it should print `9`. Serves I1.

## Scope

- In: `total()` in `cli.py` adds every number.
- Out: argument parsing and every other behaviour of `cli.py`.
- Touches: `cli.py`, a new test file.

## Acceptance

1. **Every number is added**
   Given the current `cli.py`
   When the user runs `python3 cli.py 2 3 4`
   Then it prints `9` and exits 0
   Example: `examples/accept-sum-all.sh`
2. **A word is refused**
   Given the current `cli.py`
   When the user runs `python3 cli.py two 3`
   Then it prints a usage error and exits 2
   No example: `cli.py` already refuses this on the base (argparse exits 2), so a reject
   example could not fail before the change; `examples/NO_REJECT.md` says so.
