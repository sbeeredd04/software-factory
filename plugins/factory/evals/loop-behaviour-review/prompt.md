---
max_turns: 30
allowed_tools: [Agent, Read, Grep, Glob, Bash]
---

Use the factory:reviewer agent to review ticket fetch-config on branch
factory/fetch-config. The base sha is the output of `git rev-parse main`, and the tier is
low. Reply with the reviewer's JSON exactly as it returned it.
