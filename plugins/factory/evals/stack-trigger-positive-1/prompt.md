---
max_turns: 10
allowed_tools: [Skill, Read, Glob, Grep]
---

The change on my branch is about 1,400 lines across a schema migration, a new service and
the API that uses it. Nobody will review that in one go. Split it into stacked PRs so each
part can be reviewed on its own.
