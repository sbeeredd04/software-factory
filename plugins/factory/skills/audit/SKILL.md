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

Tools: only `factory` commands, one per Bash call, plus Read, Write, Glob and Grep. No shell
pipelines, loops, heredocs, `mkdir`, `ls`, `cat` or `python`, and never open files under the
plugin folder: `factory audit guide` prints every rule you need.

The draft is written only with the Write tool. Earlier runs wrote it with a shell heredoc
(`cat > ... <<EOF`); that is not allowed, and the guard may block it. The only way to save
is `factory audit save <kind> --draft .factory/audit/drafts/<kind>.json`. To change the draft,
Write the whole file again each time; never use Edit on it (Edit is not allowed and is denied).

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
4. **Judge and read, chunk by chunk.** Open each candidate's line with Read and keep it as a
   finding or drop it with a one-line reason; none may be skipped. A `todo_no_ticket`,
   `bare_suppression` or `code_only_suppression` drop also needs `quote`: the reason text,
   copied from within 2 lines of the candidate. An issue reference (`#123`, `owner/repo#123`,
   `ENG-4`, a link) is a reason for a TODO or a suppression; a TODO needs one. The error
   code or the directive alone is not a reason; without a valid quote it stays a finding. In `hybrid` mode run
   `factory audit next <kind>`: it names the next chunk's `files`. Read each in full, then
   Write the whole draft again with those files added to `covered`, each as
   `{"path", "lines": <line count>, "last": "<last non-empty line>"}`, and the findings so far.
   Repeat until `next` says `done`. Every finding cites a line and quotes it.
5. **Save.** Write the final draft with the Write tool, then run exactly
   `factory audit save <kind> --draft .factory/audit/drafts/<kind>.json`. The kernel refuses
   a report that leaves a candidate unjudged, a hybrid report with in-scope files missing
   from `covered`, a `covered` entry whose line count or last line does not match the file,
   a finding without a file and line, a line that does not hold its
   `quote`, and a contradiction without two citations. On a refusal, fix the draft and save
   again; never guess a line. `--partial "<reason>"` is only for stopping part way: after
   you have worked through chunks with `audit next` and must stop (context or budget). It is
   never a way to skip reading, and `save` refuses it when `covered` holds no in-scope file.
   The report is then marked incomplete with "N of M files read".
6. **Report.** Per kind: the count by confidence, then the high findings as
   `path:line rule summary`, then whether the report is incomplete and why, and any
   `skipped_large` files (over 1 MB, not read). Point to
   `.factory/audit/<kind>.json` for the rest.
7. **Apply only when asked.** Run `factory audit guide apply` and follow it. Unattended runs
   stop at step 6.

## Rules

- Read-only. Never edit, delete or move a project file, and never run the project's
  commands. The only file you write is the draft under `.factory/audit/drafts/`. The
  `setup` kind reads the recipe; to refresh it, route to factory:help, which asks before it
  runs `factory profile prove`.
- `harness`: name keys, rule counts and server names only. Never copy a value from
  settings, env, MCP config or a hook command into the report or the chat, and never
  give a harness finding a `quote`: cite such files at line 0.
- Never narrow a risk class, a protected path or a permission rule in a finding's advice
  without saying it needs the director's approval.
- Reports under `.factory/audit/` are not tracked. Do not add them to git.
