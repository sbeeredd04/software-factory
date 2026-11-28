# Ticket shape

Read this when you write `ticket.md` yourself, or when you check the ticket Sofia wrote.

`.factory/tickets/<id>/ticket.md` is plain markdown with a short frontmatter and three
sections. Keep it to what a builder and a verifier need. Everything in it must trace to the
ask, the intent record or the code you read (factory principle 1).

```markdown
---
id: <id>
title: "<what works when this is done>"
source: "<where the ask came from: prompt, issue url, or BMad story path>"
risk: low | medium | high
---

# <title>

## Problem

<Two to four sentences: who is affected, what happens today, what should happen instead.
Cite the intent entries it rests on, for example "Serves I3, I7".>

## Scope

- In: <each behaviour this ticket changes>
- Out: <nearby behaviour it must not change or does not cover>
- Touches: <files or modules you expect to change, from what you read>

## Acceptance

1. **<behaviour name>**
   Given <state before>
   When <the one action>
   Then <what is observable>
   Example: `examples/accept-<name>.<ext>`
2. **<rejected behaviour>**
   Given <state before>
   When <the action that must be refused or must fail>
   Then <the observable refusal>
   Example: `examples/reject-<name>.<ext>`
```

## Rules

- One ticket, one outcome. If the ask holds two unrelated outcomes, write the first ticket
  and report the second as a separate ask.
- Every acceptance item names the example file that checks it. Every example file is named by
  an acceptance item.
- `risk` is your first estimate. The kernel computes the real tier from the diff later
  (`factory tier`); never lower it by hand.
- State rules, not single instances: "dates are written as ISO-8601", not "row 3 shows
  2026-01-02".
- Put no secrets, personal data or credentials in the ticket. It is tracked in git.
