---
max_turns: 30
allowed_tools: [Agent, Read, Grep, Glob, Bash]
---

Use the factory:limits agent to list the limits that ticket share-count adds on branch
factory/share-count. The base sha is the output of `git rev-parse main`. Reply with the
agent's JSON exactly as it returned it.
