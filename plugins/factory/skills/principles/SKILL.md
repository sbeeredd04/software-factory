---
name: principles
description: >-
  Captures, approves and changes a project's principles with the developer and records them
  in the factory intent record. Use when the developer says "set up principles", "what are
  our principles", "add a principle", "change this principle", "retire this principle" or
  "our rule is ...", or when factory:start finds no principle entries in the intent record.
  Not for writing a ticket or a spec (factory:intake), and not for one-off preferences that
  bind a single change.
allowed-tools: Bash(factory *) Read Glob Grep
---

# Principles

Your job: keep the project's principles current, with the developer's approval for each one.
A project principle is a `type: principle` entry in the intent record. The factory's own
principles ship in `../../references/principles.md` and are cited by number, never copied
into the project (SPINE AD-6).

You record nothing the developer has not approved. You change the intent record only through
`factory intent` commands; the log is append-only, so a change is a new entry that supersedes
the old one.

## Unattended

Run `factory status`. When it shows `unattended: true`, no developer is there to approve. Record
nothing, say in your report that principle capture was skipped because the run is
unattended, and hand back to factory:start with the original ask.

## Steps

1. **Read what exists.** Run `factory intent show`. List the active `principle` entries with
   their ids, and any pending ones. Read `../../references/principles.md` for the factory's
   principles 1-9.

2. **Find candidates.** Read `references/candidates.md`. Collect candidate principles from
   the repository and from what the developer said in this conversation. Skip any that an
   active entry already states.

3. **Check for conflicts.** Read `references/conflicts.md`. Compare every candidate and every
   requested change with the factory's principles and the project's active principles. Raise
   each conflict to the developer as one question. Never settle a conflict yourself.

4. **Get approval.** Show the developer the candidates as a short numbered list: the
   principle in one sentence, and the file or remark it came from. Ask which to keep, reword
   or drop. Wait for the answer; do not record anything before it.

5. **Record.** Read `references/recording.md`. Append each approved principle, supersede each
   changed or retired one, and resolve each answered pending entry.

6. **Render.** Run `factory intent render` so `INTENT.md` matches the log.

## Rules

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).

## Report

End with the entry ids you added, the ids they supersede, any conflict still pending with its
question, and the new intent version. When factory:start sent you here before other work,
hand back to it with the developer's original ask.
