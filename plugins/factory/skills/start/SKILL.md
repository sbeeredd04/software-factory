---
name: start
description: >-
  Single entry to the factory. It sends a work ask to factory begin, which picks the
  lane and opens the run, or answers a status question. Use when the developer says
  "start", "factory", "build this", "work on ticket X", "pick up the next ticket",
  "what's next", "what's running" or "factory status", or when an event or a module hands
  in work. Not for setting up or repairing the factory alone (use factory:setup).
allowed-tools: Bash(factory *), Bash(date -u +%Y%m%dT%H%M%SZ), Read, Grep, Glob
---

# Start

You are the only way into the factory (SPINE AD-14). You route. You do not edit project code.

## Keep the ask

Copy the developer's ask word for word. A long ask, or one that says "your task is to
implement...", is still an ask to route.

## Session and ticket

One session id for the conversation. Use `${CLAUDE_SESSION_ID}` when it was replaced with
an id. Otherwise mint `factory-<UTC timestamp>` once from `date -u +%Y%m%dT%H%M%SZ` and
reuse it. Use the ticket id the ask names. If it names none, make a slug: lowercase
letters, digits and hyphens, at most 40 characters. State both in one line.

## Steps

1. **Status only.** If the ask only wants to know where things stand, run `factory status`,
   read `references/status.md`, answer, and stop. Do not begin a run.
2. **Improve.** If the ask is to improve the factory, a retro, or what runs have taught us,
   invoke `factory:improve` with the verbatim ask and the session id, and stop.
3. **Begin.** One command, and not doctor, status, intent, run or tier before it:
   `factory begin <id> --session <session> --ask <verbatim ask>`
4. **Unhealthy.** If begin returns `unhealthy`, invoke `factory:setup`. When setup reports
   the project healthy, run begin once more. If it is still unhealthy, stop and report.
5. **Open decisions first.** Do not invoke `factory:principles` before the work. First sweep
   for consequences: find the existing functions that read or write the records the ask
   changes (Grep for the record and its fields). For each, settle whether the new rule or
   state must also hold there. If the ask
   leaves product decisions open that neither the ask nor the repository settles, ask the
   developer about them now, in one message, each as a question, then continue with the same
   run. Consequences the repository settles you decide, and name each in the route line as
   "also:". If nothing is open, go on to step 6. Say in the route line that the project has no
   principles yet and that "set up principles" records some.
6. **Hand off.** Invoke `factory:loop` with the ticket id, the verbatim ask, the session
   id, and the `lane` and `phase` begin returned. `approval_required: true` means a person
   decides before build. The kernel does not proceed on a timeout.
7. **Report the route** in one line: the lane, the phase, and why.

## Rules

- Read factory state through `factory` commands or by listing ticket folders. Never write
  under `.factory/`.
- Run commands yourself. If one is denied, report what was blocked, as one question.
- Ask the developer at most one message of questions: the open decisions of step 5, or which
  ticket the ask means when it names more than one.
