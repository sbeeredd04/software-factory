---
max_turns: 40
timeout_seconds: 900
allowed_tools: [Skill, Agent, Read, Glob, Grep, Bash, Write, Edit]
---

Report this bug: `parse_duration("1h30m")` in the duration helper returns 30 minutes instead
of 90 minutes. Find the minimal reproduction, add a failing check under the tests, and file
it as a GitHub issue.
