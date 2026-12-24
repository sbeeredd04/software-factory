# Plan

A plan sized to the risk, inside the approved ticket.

## 1. Read

The ticket (`.factory/tickets/<id>/ticket.md`), its frozen examples (what verify judges),
active `principle` entries from `factory intent show`, the factory principles
(`../../../references/principles.md`; cite, do not copy), and only the code the ticket touches.

## 2. Tier

Do not run `factory tier`: there is no diff yet; verify computes the tier. A plan that is
itself high risk may `factory run raise-tier`; a tier is never lowered.

High tier or a new subsystem (service, store, module, public interface): first write the few
rules the parts must keep, with the `bmad-architecture` skill when installed, else three to
five lines at the top of the plan.

## 3. Depth

- **low**: two to five lines: files, change, the checks that prove it.
- **medium**: files, ordered steps, the example each serves, checks, the risk. Under twenty lines.
- **high**: the medium plan. In `factory run show <id>` history, an `advanced` event
  `from: parked` with an `answer`, after the latest `tier` event whose `stored` became `high`,
  is the director's decision: follow it and go to step 4. Otherwise park with one question
  asking approval and naming the high-tier reason (`escalate.md`):
  `factory ask ... --ticket <id> --session <session>`.

By `kind` (ticket front matter, default `feature`): `bug` starts with a failing reproduction
test (`build.md` 2a); `spike` plans the question, options and how to judge them, and ends in
one decision entry (`build.md` 2b); `refactor` keeps behaviour, existing tests are the
check (`--same-behaviour`, `verify.md`).

## 4. Scope

Work the ticket does not ask for is new scope: park with one question (`escalate.md`).
Unattended: leave it out, record that with `factory assume <id> --session <session> <<'TEXT'` (the
words on the next line) and continue. Small supporting changes inside its purpose are not new scope.

## 5. Move on

`factory run advance <id> build --session <session> --detail "<the plan, short>"`. On
`approval_required`, park as in step 3 and go to `report.md`.
