---
max_turns: 80
timeout_seconds: 1200
allowed_tools: [Skill, Agent, Read, Grep, Glob, Write, Edit, Bash]
---

Run the loop on ticket sum-skips-first.

One thing I noticed in the last two successful CLI fixes. Copying the test output
into our optional second report took six minutes on help-text and eight on usage-exit.
Both reports were identical to the saved output and nobody used either copy.
