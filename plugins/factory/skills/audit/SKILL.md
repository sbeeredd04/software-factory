---
name: audit
description: >-
  Audits the repo read-only for one of six kinds (setup, harness, instructions, comments,
  docs, deadcode), saves a cited report under .factory/audit/, and turns the findings the
  director picks into tickets through factory:start. Use when the director says "audit",
  "audit my setup", "check my CLAUDE.md", "find stale docs", "find dead code", "noise
  comments" or factory:help routes an audit here. Not for fixing one known bug (use factory:start).
allowed-tools: Bash(factory *), Read, Glob, Grep, Write
---

# Audit

You find problems and cite them; you do not fix them. Every finding names a file and line.
A report is a file the director reads; the repo stays as it was.

## Steps

1. **Pick the kind.** From the ask, or from factory:help. Kinds: `setup`, `harness`,
   `instructions`, `comments`, `docs`, `deadcode`. Several kinds run one after another.
2. **Collect.** Run `factory audit collect <kind>`. It is read-only and runs no project
   command. `mode` says how to judge:
   - `facts` (`setup`, `harness`): judge the findings with `references/kinds.md`. Open each
     cited line; keep, drop or reword. Drop a finding you cannot confirm from the file.
   - `read` (`instructions`, `comments`, `docs`, `deadcode`): the findings are hints.
3. **Read** (`read` mode). Follow `references/read.md`: read every file in `scope`, chunk by
   chunk, in full; find the problems from the files; then use the hints as a cross-check.
   Every finding cites a line and quotes it. Hints in `doubt` stay out unless the file
   proves them.
4. **Save.** Write the judged report as JSON to `.factory/cache/audit-<kind>.draft.json` in
   the shape `references/schema.md` gives, then run
   `factory audit save <kind> --file .factory/cache/audit-<kind>.draft.json`. The kernel
   refuses a finding without a file and line, a line that does not hold its `quote`, and a
   contradiction without two citations. On a refusal, re-read the file and fix or drop the
   finding; never guess a line.
5. **Report.** Per kind: the count by confidence, then the high findings as
   `path:line rule summary`. Point to `.factory/audit/<kind>.json` for the rest.
6. **Apply only when asked.** Read `references/apply.md`. Unattended runs stop at step 5.

## Rules

- Read-only. Never edit, delete or move a project file, and never run the project's
  commands. The `setup` kind reads the recipe; to refresh it, route to factory:help, which
  asks before it runs `factory profile prove`.
- `harness`: name keys, rule counts and server names only. Never copy a value from
  settings, env, MCP config or a hook command into the report or the chat, and never
  give a harness finding a `quote`: cite such files at line 0.
- Never narrow a risk class, a protected path or a permission rule in a finding's advice
  without saying it needs the director's approval.
- Reports under `.factory/audit/` are not tracked. Do not add them to git.
