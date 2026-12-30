---
name: intake
description: >-
  Turns the director's ask into an approved factory ticket with frozen acceptance examples
  under .factory/tickets/. Use when the director says "make a ticket for", "write the spec
  for", "intake this" or "turn this into a ticket". Not for building or verifying an approved
  ticket (factory:loop), and not for recording project principles (factory:principles).
allowed-tools: Bash(factory *) Bash(date -u +%Y%m%dT%H%M%SZ) Bash(git rev-parse *) Bash(git fetch *) Bash(git branch *) Bash(git status *) Read Write Edit Glob Grep Skill
---

# Intake

Turn one ask into `.factory/tickets/<id>/` (`ticket.md` plus `examples/`). End with the examples
frozen and the run in phase `plan`, or the run parked with one question.

You (or BMad's Sofia) write only `tickets/<id>/ticket.md` and `tickets/<id>/examples/`; change
everything else under `.factory/` (`examples.lock`, `runs/`, `intent/`) through `factory`.

## Session

Every `--session` is the one id factory:start or the loop gave you. None: `${CLAUDE_SESSION_ID}`
if replaced with an id, else mint `factory-<UTC timestamp>` once from `date -u +%Y%m%dT%H%M%SZ`
and state it. Never a second id (`claimed_by_other` later).

## Steps

1. **Ground.** `factory intent show` (active specs, principles, pending entries),
   `../../references/principles.md`, and the code the ask touches.

2. **Pick the id.** An id passed by factory:start or the loop, or an ask naming an existing
   `.factory/tickets/<id>/` -> keep it (resume). Else a short lower-case slug of the outcome
   (`csv-export-dates`) unused under `.factory/tickets/`, also when Sofia writes it.

3. **Open or resume.** `factory run show <id>`.
   - `not_found`: `factory config get run.integration_branch`, `git fetch origin <branch>`,
     `git rev-parse origin/<branch>` (no remote or failed fetch: `git rev-parse HEAD`, say so).
     Then `factory run create <id> --branch factory/<id> --base-sha <sha>`. Follow-up of an open
     pull request (`source: "follow-up of <old id>"`): use the old run's branch and
     `git rev-parse origin/<old branch>` as base.
   - Then `factory run claim <id> --session <session>`.
   - `ground`: `factory run advance <id> intake --session <session>`.
   - `parked` with a director answer: see "When the answer comes" in `references/questions.md`.
   - `parked`, no answer: report its `question`, release the claim, stop.
   - `intake`: resume at the first step whose output is missing.
   - Any other phase: past intake; stop and report it.
   Write examples only in phase `intake`.

4. **Intent gap?** For state or boundary changes use `../../references/design.md`
   to find the shortest sequence on which the designs disagree before settling scope.
   Read `references/questions.md` and park when it says.
   Unattended (`factory status` shows `unattended: true`): park only for a class-I action
   (`factory authority show`), a high-tier run or a principle conflict. Anything else (new
   scope, an intent mismatch, a spec contradiction): record the narrowest reading with
   `factory assume <id> --session <session> <<'TEXT'` (the words on the next line), state it in
   Scope and continue.

5. **Write the ticket.** BMad installed -> `references/bmad.md` (Sofia writes it). Else write
   `ticket.md` per `references/ticket-shape.md`. Set `kind` (`feature`, `bug`, `refactor`,
   `spike`) and, only when the director names a dependency, `after: [<id>, ...]`.

6. **Write the examples** per `references/examples.md`, under `.factory/tickets/<id>/examples/`.

7. **Record the spec.**
   `factory intent append --type spec --source intake --text "<id>: <one-paragraph spec>"`
   (add `--supersedes I<n>` when it replaces one), then `factory intent render`.

8. **Freeze.** `factory freeze <id>`, then `factory verify-lock <id>`; confirm `ok` is true.
   `missing_examples`, `unusable_example` -> add or correct the case, freeze again. `already_frozen` -> the run left intake;
   stop and report.

9. **Hand off.** `factory run advance <id> plan --session <session> --detail "examples frozen"`.
   Sent by factory:start -> keep the claim and invoke `factory:loop` now with the ticket id, the
   verbatim ask and the session id. Ticket alone requested ->
   `factory run release <id> --session <session>`.

## Refusals

- `claimed_by_other`: stop; report the ticket and when the lease ends. Do not take it over.
- `illegal_transition`: `factory run show <id>`, follow step 3 for that phase.
- `not_frozen`: redo step 8, then step 9.

## Report

Ticket id, phase, intent entry id, frozen examples, question if parked.
