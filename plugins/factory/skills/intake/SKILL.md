---
name: intake
description: >-
  Turns a developer's ask into an approved factory ticket with frozen acceptance examples
  under .factory/tickets/. Use when factory:start routes an ask that has no approved ticket,
  or the developer says "make a ticket for", "write the spec for", "intake this" or "turn
  this into a ticket". Not for building or verifying an approved ticket (factory:loop), and
  not for recording project principles (factory:principles).
allowed-tools: Bash(factory *) Bash(date -u +%Y%m%dT%H%M%SZ) Bash(git rev-parse *) Bash(git fetch *) Bash(git branch *) Bash(git status *) Read Write Edit Glob Grep Skill
---

# Intake

Your job: turn one ask into one ticket at `.factory/tickets/<id>/` that the loop can build and
an independent verifier can check. The ticket holds `ticket.md` (problem, scope, acceptance)
and `examples/` with at least one `accept-*` case and one `reject-*` case, or `NO_REJECT.md`
saying why none applies. You end with the examples frozen and the run in phase `plan`, or the
run parked with one question.

Intake is the one place outside the CLI that writes under `.factory/`: you, or BMad's Sofia,
write `tickets/<id>/ticket.md` and `tickets/<id>/examples/` only. Change everything else
(`examples.lock`, `runs/`, `intent/`) through `factory` commands.

## Session

Every `--session` value below is the same id: the one factory:start or the loop handed you,
unchanged. If you were invoked directly with none, use `${CLAUDE_SESSION_ID}` when that text
was replaced with an id; otherwise mint one once as `factory-<UTC timestamp>` from
`date -u +%Y%m%dT%H%M%SZ` and state it in one line. A second id makes the loop fail later
with `claimed_by_other`.

## Steps

1. **Ground.** Run `factory intent show`. Read the active specs and principles, and any
   pending entries. Read `../../references/principles.md` for the factory's principles.
   Look at the code the ask touches with Read, Glob and Grep.

2. **Pick the ticket id.** If factory:start or the loop passed an id, or the ask names a
   ticket whose `.factory/tickets/<id>/` exists, keep that id: this is a resume. Otherwise
   use a short lower-case slug of the outcome, such as `csv-export-dates`, that no folder
   under `.factory/tickets/` uses. Use a slug when Sofia writes the ticket too;
   `references/bmad.md` records her story reference. Ids use letters, digits, `-`, `_`, `.`.

3. **Open or resume the run.** Run `factory run show <id>`.
   - `not_found`: use the loop's base. Run `factory config get run.integration_branch`,
     `git fetch origin <branch>`, then `git rev-parse origin/<branch>`. With no remote or a
     failed fetch, use `git rev-parse HEAD` and say so in your report. Then
     `factory run create <id> --branch factory/<id> --base-sha <sha>`. For a follow-up of
     an open pull request (`source: "follow-up of <old id>"`), use the old run's branch and
     `git rev-parse origin/<old branch>` as the base instead.
   - Then `factory run claim <id> --session <session>`.
   - Phase `ground`: run `factory run advance <id> intake --session <session>`.
   - Phase `parked` with an answer from the developer: resume as `references/questions.md`
     says ("When the answer comes"), with `--answer`.
   - Phase `parked` with no answer yet: report its `question`, release the claim, and stop.
   - Phase `intake`: resume at the first step whose output is missing.
   - Any other phase: the ticket is already past intake. Stop and report the phase.
   Write examples only while the phase is `intake`; the guard denies them otherwise.

4. **Check for an intent gap.** Read `references/questions.md`. If the ask cannot become a
   checkable accept case without a guess that changes scope, or it conflicts with an active
   spec or principle, park the run:
   `factory run advance <id> parked --session <session> --question "<one question>"`.
   Then `factory run release <id> --session <session>`, so the session that gets the answer
   can claim the run. Report the question, your recommendation and the evidence, then stop.
   Run `factory status`; when it shows `unattended: true`, never wait for an answer;
   parking with the one question is the correct outcome there.

5. **Write the ticket.** If BMad is installed in the project, read `references/bmad.md` and
   have Sofia write it. Otherwise read `references/ticket-shape.md` and write `ticket.md`
   yourself in the same shape. Set `kind` (`feature`, `bug`, `refactor`, `spike`) and,
   when the developer says this ticket depends on another, `after: [<id>, ...]`.

6. **Write the examples.** Read `references/examples.md`. Write the cases under
   `.factory/tickets/<id>/examples/`.

7. **Record the spec in intent.** Append one entry that states what this ticket commits to:
   `factory intent append --type spec --source intake --text "<id>: <one-paragraph spec>"`.
   If it replaces an earlier spec, add `--supersedes I<n>`. Then run `factory intent render`.

8. **Freeze.** Run `factory freeze <id>`, then `factory verify-lock <id>` and confirm `ok` is
   true. The kernel refuses to leave intake for plan until this lock verifies. On `missing_examples`, add the missing case and freeze again. On `already_frozen`,
   the run left intake; stop and report it, because changing frozen examples takes a new
   intent entry and a new intake.

9. **Hand to the loop.** Run
   `factory run advance <id> plan --session <session> --detail "examples frozen"`.
   When factory:start sent you, keep the claim and invoke `factory:loop` with the ticket
   id, the verbatim ask and the session id now; the ask is a change, not only a ticket.
   Release the claim with `factory run release <id> --session <session>` only when the
   developer asked for the ticket alone.

## Refusals

- `claimed_by_other`: another session holds the ticket. Stop and report which ticket and when
  the lease ends; do not take it over before then.
- `lease_expired`: run `factory run claim <id> --session <session>` again, then retry.
- `question_required`: add `--question` naming what the developer must decide.
- `illegal_transition`: run `factory run show <id>` and follow step 3 for the phase you find.
- `not_frozen`: the examples are not frozen or changed since the freeze. Run step 8 again,
  then retry step 9.

## Rules

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).

## Report

End with the ticket id, the phase, the intent entry id, the frozen example files, and the
question if you parked.
