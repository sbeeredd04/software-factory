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

Find and cite problems; never fix them.

Tools: one `factory` command per Bash call, plus Read, Write, Glob and Grep. No pipelines,
loops, heredocs, `mkdir`, `ls`, `cat` or `python`; never open plugin files. Write the draft
only with Write, the whole file each time; never Edit it (denied).

## Steps

1. **Pick the kind** from the ask or factory:help: `setup`, `harness`, `instructions`,
   `comments`, `docs`, `deadcode`. Several kinds run one after another.
2. **Get the rules.** Run `factory audit guide <kind>` with the kind (for example
   `factory audit guide docs`) and follow its `guide` text.
3. **Collect.** `factory audit collect <kind>` gives `candidates`,
   each with an `id`, `draft` (`.factory/audit/drafts/<kind>.json`) and `mode`:
   - `facts` (`setup`, `harness`): open each cited line; keep, drop or reword. Drop what the
     file does not confirm.
   - `judge` (`deadcode`): judge every candidate; you may add findings.
   - `hybrid` (`instructions`, `comments`, `docs`): judge every candidate, and read the files
     in `scope` for the `read_for` problems.
4. **Judge and read, chunk by chunk.** Open each candidate's line with Read; keep it as a
   finding or drop it with a one-line reason (TODO and suppression drops need a `quote`: see
   the guide). In `hybrid`, run `factory audit next <kind>`, read its `files` in full, Write
   the whole draft with them added to `covered` and the findings so far; repeat until `done`.
5. **Save.** Write the final draft with Write, then run exactly
   `factory audit save <kind> --draft .factory/audit/drafts/<kind>.json`. On a refusal, fix
   the draft and save again; never guess a line. `--partial "<reason>"` is only for stopping
   part way after chunks from `audit next` (context or budget), never to skip reading; the
   report is marked incomplete with "N of M files read".
6. **Report.** Per kind: the count by confidence, the high findings as
   `path:line rule summary`, whether the report is incomplete and why, and any
   `skipped_large` files (over 1 MB, not read). Point to `.factory/audit/<kind>.json`.
7. **Apply only when asked.** Run `factory audit guide apply` and follow it. Unattended runs
   stop at step 6.

## Rules

- Read-only: never edit, delete or move a project file, and never run the project's commands.
  The only file you write is the draft. `setup` reads the recipe; to refresh it, route to
  factory:help, which asks before it runs `factory profile prove`.
- `harness`: name keys, rule counts and server names only. Never copy a value from settings,
  env, MCP config or a hook command into the report or the chat; cite such files at line 0
  with no `quote`.
- Advice that narrows a risk class, a protected path or a permission rule must say it needs
  the director's approval.
- Do not add reports under `.factory/audit/` to git.
