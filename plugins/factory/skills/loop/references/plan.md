# Plan

Goal: a plan sized to the risk, inside the approved ticket.

## 1. Read what binds the plan

- The ticket: `.factory/tickets/<id>/ticket.md`.
- Each frozen example in `.factory/tickets/<id>/examples/`. These are what verify judges.
- Active `principle` entries from `factory intent show`.
- The factory's own principles: `../../../references/principles.md` (plugin level). Cite
  them; do not copy them.
- The code the ticket touches. Read only what you need.

## 2. Set the tier

1. Run `factory tier <id>`. Before any build the diff is empty, so it usually returns the
   stored tier.
2. List the files you expect to change. Read `factory config get tier.protected_paths`.
   If any planned file matches a protected path, or you expect more lines than
   `factory config get tier.high_lines`, run
   `factory run raise-tier <id> high --session <session>`.
   Above `tier.medium_lines`, raise to `medium` the same way.
3. A tier is raised, never lowered. Do not argue it down.

## 2a. Fix the invariants first for big changes

For a high tier, or a change that adds a new subsystem (a new service, store, module or
public interface), use the `bmad-architecture` skill when it is installed to write down
the few rules the parts must keep before you plan the steps. Keep its output short and
cite it in the plan. When it is not installed, list those rules yourself in three to five
lines at the top of the plan.

## 3. Write the plan at the tier's depth

- **low**: two to five lines: files, the change, the checks that prove it.
- **medium**: files, steps in order, the example each step serves, the checks to run,
  and the risk you see. Keep it under twenty lines.
- **high**: write the medium plan. Then read the history in `factory run show <id>`. An
  `advanced` event with `from: parked` and an `answer`, after the latest `tier` event whose
  `stored` became `high`, is the developer's decision on the plan: follow it, adjust the
  plan to it, and go on to step 4. Otherwise do not build: park with one question that
  asks for approval of the plan and names the reason for the high tier (`escalate.md`
  gives its shape):
  `factory run advance <id> parked --session <session> --question "<one question>"`.
  The kernel enforces this: step 5 is refused with `approval_required` until an answered
  park comes after the latest raise to high. On that refusal, park as above.

## 3a. Shape the plan by kind

Read `kind` from the ticket front matter (default `feature`).

- `bug`: step one of the plan is a test that reproduces the bug and fails on the current
  code; the fix comes after it (`build.md`, section "Bug: reproduce first").
- `spike`: the plan is the question, the options and how you will judge them. The
  outcome is one decision entry, not code (`build.md`, section "Spike").
- `refactor`: behaviour stays the same; the existing tests are the check.

## 4. Check scope

If the plan needs work the ticket does not ask for, that is new scope. Park with one
question (see `escalate.md`) instead of building it. Small, necessary supporting changes
inside the ticket's purpose are not new scope.

## 5. Move on

`factory run advance <id> build --session <session> --detail "<the plan, short>"`

On `approval_required`, park as in step 3 (high) and go to `report.md`. The detail is
stored in the run history, so the plan survives a crash.
