---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Skill, Agent, Read, Glob, Grep, Bash, Write, Edit]
---

Intake this as ticket id `cli-version-flag`: add a `--version` flag to `cli.py` that prints `0.1.0` and exits with status 0.

Accept case: `python3 cli.py --version` prints `0.1.0` and exits 0.
Reject case: `python3 cli.py --verison` (a typo) prints a usage error and exits 2.

Nothing else is in scope. There are no open questions; do not park the ticket.
