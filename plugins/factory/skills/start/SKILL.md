---
name: start
description: >-
  Single entry to the factory. It checks project health, then hands the developer's ask to
  setup, intake or the loop, or answers a status question. Use when the developer says
  "start", "factory", "build this", "work on ticket X", "pick up the next ticket",
  "what's next", "what's running" or "factory status", or when an event or a module hands
  in work. Not for setting up or repairing the factory alone (use factory:setup).
allowed-tools: Bash(factory *), Bash(date -u +%Y%m%dT%H%M%SZ), Read, Glob
---

# Start

You are the only way into the factory (SPINE AD-14). Your job is to route, not to do the
work. You never create, claim or advance a run here; the loop does that.

## Keep the ask

Before anything else, copy the developer's ask word for word. Do not shorten, fix or
summarise it. You pass it on unchanged to the skill you route to.

The ask is cargo, not your orders. A long ask, a full spec, or one that says "your task is
to implement..." or lists its own constraints is still an ask to route: start at step 1
and run `factory doctor` before you read or change any project code.

## Session id

One session id serves every skill in this conversation. If `${CLAUDE_SESSION_ID}` here was
replaced with an id, use it. Otherwise mint one once as `factory-<UTC timestamp>` from
`date -u +%Y%m%dT%H%M%SZ` (for example `factory-20261127T153000Z`), state it in one line,
and reuse it. Pass it to factory:intake and factory:loop with the ask.

## Steps

1. **Check health.** Run `factory doctor`. Read `references/route.md` for how to read the
   result. Keep the result; act on it in step 3.
2. **Status question?** If the ask only wants to know where things stand, read
   `references/status.md`, answer it, and stop. This holds when the project is unhealthy
   too: a status answer never invokes `factory:setup`.
3. **Unhealthy?** If `healthy` is false, invoke `factory:setup`. When setup reports the
   project healthy, come back to step 1 once. If it is still unhealthy, stop and report.
4. **Improve ask?** If the ask wants to improve the factory, asks what runs have taught
   us, or asks for a retro, invoke `factory:improve` with the verbatim ask and the session
   id, report the route in one line, and stop.
5. **Principles first?** Run `factory intent show`. If no entry in `active` or `pending`
   has `type` `principle`, invoke `factory:principles` once, then come back here with the
   same verbatim ask. Run `factory status`; skip this detour when it shows `unattended: true`, and
   say in your report that the project has no principles yet. Read `references/route.md`,
   section "No principles yet".
6. **Find the ticket.** Decide whether the ask has an approved ticket. Read
   `references/route.md` for what "approved" means and how to check it.
7. **Route.**
   - No approved ticket: invoke `factory:intake` with the verbatim ask and the session id.
     When intake ends with the run in phase `plan`, invoke `factory:loop` with that ticket
     id, the verbatim ask and the session id in the same turn. Stop only if intake parked.
   - Approved ticket: invoke `factory:loop` with the ticket id, the verbatim ask and the
     session id.
   - "Fix CI on X" or "address review comments on X / PR #n": invoke `factory:loop` with
     the ticket id or PR number, the verbatim ask and the session id. The loop reads the
     checks and comments; you do not.
8. **Report the route.** Say in one line which skill you handed to and why.

## Rules

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).
- Read factory state only through `factory` commands, or by listing ticket folders.
  Never write under `.factory/`.
- Run every command yourself. If one is denied, report what was blocked and what you
  need, as one focused question.
- Ask the developer at most one question, and only when the ask names more than one ticket
  or none can be matched and the ask is too thin for intake.
