# Ticket shape

Use this shape to write a ticket and to check one Sofia wrote. Everything must trace to the ask, the intent record or the
code (factory principle 1).

```markdown
---
id: <id>
title: "<what works when this is done>"
source: "<where the ask came from: prompt, issue url, or BMad story path>"
risk: low | medium | high
kind: feature | bug | refactor | spike
after: []
---

# <title>

## Problem

<2-4 sentences: who, today, should. Cite intent entries: "Serves I3, I7".>

## Scope

- In: <behaviours changed>
- Out: <nearby behaviour not changed or not covered>
- Touches: <files or modules expected to change>

## Acceptance

1. **<behaviour name>**
   Given <state before>
   When <the one action>
   Then <what is observable>
   Example: `examples/accept-<name>.<ext>`
2. **<rejected behaviour>**
   Given <state before>
   When <the action that must be refused or fail>
   Then <the observable refusal>
   Example: `examples/reject-<name>.<ext>`
```

## Rules

- `kind`: `feature` by default; `bug` for wrong behaviour that exists today (Problem states
  input, steps, actual and expected); `refactor` when behaviour must stay the same; `spike`
  when the outcome is a decision (one Acceptance item: a decision entry `<id>: ...` answering
  the ticket's question; the loop writes no code).
- `after`: ticket ids this depends on, only when the director says so ("after X", "depends
  on X"); else `after: []`.
- One outcome per ticket; a second unrelated one -> report it as a separate ask.
- `risk` is your first estimate; the kernel computes the real tier (`factory tier`). Never
  lower it by hand.
- State rules, not instances: "dates are ISO-8601", not "row 3 shows 2026-01-02".
- No secrets, personal data or credentials (tracked in git).
