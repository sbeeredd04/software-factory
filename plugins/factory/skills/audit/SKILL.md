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
   command. It lists `candidates`, each with an `id`; `mode` says what else to do:
   - `facts` (`setup`, `harness`): judge the candidates with `references/kinds.md`. Open
     each cited line; keep, drop or reword. Drop one you cannot confirm from the file.
   - `judge` (`deadcode`): judge every candidate one by one; you may add findings.
   - `hybrid` (`instructions`, `comments`, `docs`): judge every candidate one by one, and
     read the files in `scope` for the problems in `read_for`, which no rule finds.
3. **Judge and read.** Follow `references/read.md`. Open each candidate's line and keep it as a
   finding or drop it with a one-line reason; none may be skipped. In `hybrid` mode read every
   chunk of `scope` in full and list the files you read in `covered`. Every finding cites a
   line and quotes it.
4. **Save.** Write the judged report as JSON to `.factory/cache/audit-<kind>.draft.json` in
   the shape `references/schema.md` gives, then run
   `factory audit save <kind> --file .factory/cache/audit-<kind>.draft.json`. The kernel
   refuses a report that leaves a candidate unjudged, a finding without a file and line, a
   line that does not hold its `quote`, and a contradiction without two citations. On a
   refusal, re-read the file and fix or drop the finding; never guess a line. `save` returns
   the in-scope files no pass covered under `uncovered`.
5. **Report.** Per kind: the count by confidence, then the high findings as
   `path:line rule summary`, then the uncovered files, if any. Point to `.factory/audit/<kind>.json` for the rest.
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
