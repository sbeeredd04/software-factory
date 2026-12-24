---
name: audit
description: >-
  Audits the repo read-only for one of six kinds (setup, harness, instructions, comments,
  docs, deadcode), saves a cited report under .factory/audit/, and turns the findings the
  director picks into tickets through factory:start. Use when the director says "audit",
  "audit my setup", "check my CLAUDE.md", "find stale docs", "find dead code", "noise
  comments" or factory:help routes an audit here. Not for fixing one known bug (use factory:start).
allowed-tools: Bash(factory *), Read, Glob, Grep, Write, Agent
disallowed-tools: Edit
---

# Audit

Find and cite problems; never fix them.

Tools: one `factory` command per Bash call, plus Read, Write, Glob, Grep, and Agent for chunk
agents. No pipelines, loops, heredocs, `mkdir`, `ls`, `cat` or `python`; never open plugin
files. Write a draft only with Write, the whole file each time; never Edit it (denied).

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
4. **Judge.** Open each candidate's line with Read; keep it as a finding or drop it with a
   one-line reason (TODO and suppression drops need a `quote`: see the guide). Skip none. In
   `hybrid` this happens chunk by chunk, in step 5.
5. **Read, one agent per chunk (`hybrid`).** Run `factory audit next <kind>`: `chunks` is the
   number of chunks, `chunks_open` the ones not read yet.
   - One chunk: read its `files` in full and judge its `candidates` yourself, then Write the
     draft with the files in `covered`.
   - More than one: spawn one subagent per open chunk with the Agent tool, several at a time,
     and do not read the chunks yourself. Give each this prompt, with `<kind>` and `<n>` filled
     in: "You audit chunk <n> of the <kind> audit, read-only. Run `factory audit guide <kind>`
     for the rules, then `factory audit next <kind> --chunk <n>`: it gives `files`, `candidates`
     and `chunk_draft`. Read every file in full, first line to last. Judge every candidate.
     Write `chunk_draft` with the Write tool as {covered, findings, dropped}; each covered entry
     is {path, lines, last}. Then run `factory audit save <kind> --chunk <n>`, fix what it lists
     under rejected, unjudged and uncovered, Write the whole draft again and save again. Use only
     factory commands (one per Bash call), Read, Glob, Grep and Write: never Edit, heredocs or
     pipelines. Reply with the save output."
   - Meanwhile run `factory audit wait <kind>`. It returns when every chunk is stored; when it
     times out it names the missing ones, and you run it again. Never wait with `sleep`, Monitor
     or a loop. Save only when every agent has replied: one may still be correcting its chunk.
   - Judge what `next` lists under `outside_chunks` in your own draft.
6. **Save.** Run `factory audit save <kind>`, with
   `--draft .factory/audit/drafts/<kind>.json` when you wrote one; it merges the stored chunks.
   What does not hold is listed under `rejected` with why: fix an item that names `chunk` N in
   that chunk's draft and run `save --chunk N`, the rest in your draft, and save again; never
   guess a line. `--partial "<reason>"` is only for stopping part way after at least one whole
   chunk (context or budget), never to skip reading; the report is marked incomplete with
   "N of M files read".
7. **Report.** Per kind: the count by confidence, the high findings as
   `path:line rule summary`, whether the report is incomplete and why, the `rejected` count, and
   any `skipped_large` files (over 1 MB, not read). Point to `.factory/audit/<kind>.json`.
8. **Apply only when asked.** Run `factory audit guide apply` and follow it. Unattended runs
   stop at step 7.

## Rules

- Read-only: never edit, delete or move a project file, and never run the project's commands.
  The only files you write are drafts under `.factory/audit/drafts/`. `setup` reads the recipe;
  to refresh it, route to factory:help, which asks before it runs `factory profile prove`.
- `harness`: name keys, rule counts and server names only. Never copy a value from settings,
  env, MCP config or a hook command into the report or the chat; cite such files at line 0
  with no `quote`.
- Advice that narrows a risk class, a protected path or a permission rule must say it needs
  the director's approval.
- Do not add reports under `.factory/audit/` to git.
