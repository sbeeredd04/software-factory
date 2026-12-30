---
name: principles
description: >-
  Captures, approves and changes a project's principles with the director and records them
  in the factory intent record. Use when the director says "set up principles", "what are
  our principles", "add a principle", "change this principle", "retire this principle" or
  "our rule is ...". Not for writing a ticket or a spec (factory:intake), and not for one-off preferences that
  bind a single change.
allowed-tools: Bash(factory *) Read Glob Grep
---

# Principles

A project principle is a `type: principle` entry in the intent record. Factory principles 1-9
live in `../../references/principles.md`; cite them by number, never copy them into the project.

Record nothing the director has not approved. Change the intent record only through
`factory intent` commands.

## Unattended

Run `factory status`. If it shows `unattended: true`: record nothing, report that principle
capture was skipped because the run is unattended, and stop.

## Steps

1. Run `factory intent show`. List active and pending `principle` entries with ids. Read
   `../../references/principles.md`.
2. Collect candidates per `references/candidates.md`.
3. Check every candidate and requested change for conflicts per `references/conflicts.md`.
   Never settle a conflict yourself.
4. Show the candidates as a short numbered list: one-sentence principle and its source. Ask
   which to keep, reword or drop. Record nothing before the answer.
5. Record per `references/recording.md`: append approved, supersede changed or retired,
   resolve answered pending entries.
6. Run `factory intent render` and `factory principle show`. For each changed rule, check
   whether a proven check still covers it. Follow the guidance in `references/recording.md`.

## Report

Entry ids added, ids they supersede, any conflict still pending with its question, and the new
intent version. For each coverage gap, name the former and current ids, what the checks
no longer protect and the next step for the new rule.
