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

You find problems and cite them; you do not fix them. Every finding names a file and line.
A report is a file the director reads; the repo stays as it was.

Tools: only `factory` commands, one per Bash call, plus Read, Write, Glob, Grep and Agent (for
chunk agents). No shell
pipelines, loops, heredocs, `mkdir`, `ls`, `cat` or `python`, and never open files under the
plugin folder: `factory audit guide` prints every rule you need.

The draft is written only with the Write tool. Earlier runs wrote it with a shell heredoc
(`cat > ... <<EOF`); that is not allowed, and the guard may block it. Save only with
`factory audit save` (step 6, or `--chunk N` for a chunk draft). To change a draft,
Write the whole file again each time; never use Edit on it (the skill disallows Edit).

## Steps

1. **Pick the kind.** From the ask, or from factory:help. Kinds: `setup`, `harness`,
   `instructions`, `comments`, `docs`, `deadcode`. Several kinds run one after another.
2. **Get the rules.** Run `factory audit guide <kind>`. Its `guide` text holds the judging and
   reading rules for the kind and the draft shape. Follow it.
3. **Collect.** Run `factory audit collect <kind>`. It runs no project command. It lists
   `candidates`, each with an `id`, and `draft`, the path for your draft
   (`.factory/audit/drafts/<kind>.json`); `mode` says what else to do:
   - `facts` (`setup`, `harness`): open each cited line; keep, drop or reword. Drop one
     you cannot confirm from the file.
   - `judge` (`deadcode`): judge every candidate one by one; you may add findings.
   - `hybrid` (`instructions`, `comments`, `docs`): judge every candidate one by one, and
     read the files in `scope` for the problems in `read_for`, which no rule finds.
4. **Judge.** Open each candidate's line with Read and keep it as a finding or drop it with
   a one-line reason; none may be skipped. A `todo_no_ticket`, `bare_suppression` or
   `code_only_suppression` drop also needs `quote`: the reason text, copied from within 2
   lines of the candidate. An issue reference (`#123`, `owner/repo#123`, `ENG-4`, a link) is
   a reason for a TODO or a suppression; a TODO needs one. The error code or the directive
   alone is not a reason; without a valid quote it stays a finding. Every finding cites a
   line and quotes it: 8 characters or more, the whole line, or the line's whole comment.
5. **Read, one agent per chunk (`hybrid`).** Run `factory audit next <kind>`; `chunks` is
   the number of chunks and `chunks_open` the ones not yet read.
   - One chunk: do it yourself, as a chunk agent would (below).
   - More than one: spawn one subagent per open chunk with the Agent tool, several at a
     time. You only assemble: do not read the chunks yourself. The kernel refuses a final
     save until every chunk is saved with `--chunk N`; one draft for all chunks is refused. Give each this prompt, with
     `<kind>` and `<n>` filled in: "You audit chunk <n> of the <kind> audit, read-only.
     Run `factory audit guide <kind>` for the rules, then `factory audit next <kind>
     --chunk <n>`: it gives `files`, `candidates` and `chunk_draft`. Read every file in full, first line to last.
     Judge every candidate. Write `chunk_draft` with the Write tool as {covered, findings,
     dropped}; each covered entry is {path, lines, last}. Then run `factory audit save
     <kind> --chunk <n>`, fix what it lists under rejected, unjudged and uncovered, Write the
     whole draft again and save again. Use only factory commands (one per Bash call), Read,
     Glob, Grep and Write: never Edit, heredocs or pipelines. Reply with the save output."
   - While they work, run `factory audit wait <kind>`: it returns when every chunk is stored
     and fails after its timeout naming the missing ones; then run it again. Never wait with
     `sleep`, Monitor or a shell loop. After a complete final save a late chunk save is refused
     with `report_final`: the audit for this commit is done, so ignore it.
   - Judge the candidates `next` lists under `outside_chunks` (files no chunk holds) in your
     own draft, `.factory/audit/drafts/<kind>.json`.
6. **Save.** Run `factory audit save <kind>`. It merges the saved chunks with your draft
   (written with Write, if you have one; `judge` and `facts` kinds have only the draft:
   `factory audit save <kind> --draft .factory/audit/drafts/<kind>.json`). Findings that
   hold are saved; each one that does not (a quote not on its line, a candidate nobody
   judged) is listed in `rejected` with why. The drafts and stored chunks are then kept:
   fix a rejected item that names `chunk` N in that chunk's draft and run `save --chunk N`
   (or ask its agent to), fix the rest in your draft, and save again; never guess a line.
   The whole save is refused only for a draft that is not the right JSON shape, `covered`
   entries whose line count or last line does not match the file, chunks not read, and, with
   more than one chunk, chunks not stored with `--chunk N`. `--partial "<reason>"` is only for a genuine stop (context or budget) after at
   least one whole chunk was read, never instead of reading; the report is then marked
   incomplete with "N of M files read".
7. **Report.** Per kind: the count by confidence, then the high findings as
   `path:line rule summary`, then whether the report is incomplete and why, the `rejected` count, and any
   `skipped_large` files (over 1 MB, not read). Point to
   `.factory/audit/<kind>.json` for the rest.
8. **Apply only when asked.** Run `factory audit guide apply` and follow it. Unattended runs
   stop at step 7.

## Rules

- Read-only. Never edit, delete or move a project file, and never run the project's
  commands. The only files you write are drafts under `.factory/audit/drafts/`. The
  `setup` kind reads the recipe; to refresh it, route to factory:help, which asks before it
  runs `factory profile prove`.
- `harness`: name keys, rule counts and server names only. Never copy a value from
  settings, env, MCP config or a hook command into the report or the chat, and never
  give a harness finding a `quote`: cite such files at line 0.
- Never narrow a risk class, a protected path or a permission rule in a finding's advice
  without saying it needs the director's approval.
- Reports under `.factory/audit/` are not tracked. Do not add them to git.
