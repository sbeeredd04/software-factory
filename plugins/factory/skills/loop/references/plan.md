# Plan

A plan sized to the risk, inside the approved ticket.

## 1. Read

The ticket (`.factory/tickets/<id>/ticket.md`), its frozen examples (what verify judges),
active `principle` entries from `factory intent show`, the factory principles
(`../../../references/principles.md`; cite, do not copy), and only the code the ticket touches.

Before choosing a design for a state or boundary change, use
`../../../references/design.md`. Identify the invariant, a sequence that
could break it and the existing behaviour to preserve. Reuse intake's work.

## 2. Tier

Do not run `factory tier`: there is no diff yet; verify computes the tier. A plan that is
itself high risk may `factory run raise-tier`; a tier is never lowered.

High tier or a new subsystem (service, store, module, public interface): first write the few
rules the parts must keep, with the `bmad-architecture` skill when installed, else three to
five lines at the top of the plan.

## 3. Depth

- **low**: two to five lines: files, change, the checks that prove it.
- **medium**: files, ordered steps, the example each serves, checks, the risk. Under twenty lines.
- **high**: the medium plan. State the change, limits and check in one line for
  approval. Settle scope and freeze the examples before requesting it in step 5.

By `kind` (ticket front matter, default `feature`): `bug` starts with a failing reproduction
test (`build.md` 2a); `spike` plans the question, options and how to judge them, and ends in
one decision entry (`build.md` 2b); `refactor` keeps behaviour, existing tests are the
check (`--same-behaviour`, `verify.md`).

## 4. Scope

Leave an incidental finding unassigned. If the acceptance check itself needs new scope,
park with one question (`escalate.md`).
Unattended: leave it out, record that with `factory assume <id> --session <session> <<'TEXT'` (the
words on the next line) and continue. Small supporting changes inside its purpose are not new scope.

Name the original acceptance check, what would disprove the suspected cause and where to stop.
Record side findings once as in the loop. A finding alone starts no new work.
For a change to shared behaviour preview `factory feature affected --file <path>`
with each planned path. Follow `reasons` through readers. Look at `unmatched` paths and
skipped features for gaps. Identify the smallest example that checks the outcome where
a person experiences it. An empty map leaves the usual search for consumers in place.
If independent checks can overlap, use `factory feature parallel` to inspect conflicts.
Read `coverage_gaps` in both previews. Trace `reads_without_writer` to a producer or
external source. Check `without_tests` manually. Treat an empty map or unmapped work as
unknown even when `group` lists it. Confirm claims, dependencies and resource limits
before dispatch. Give each worker one question to settle. One owner integrates and
verifies the combined change.

## 5. Move on

Use frozen examples unchanged. Escalate a missing or mismatched prior lock.
On a fresh full or high plan, including an imported feature, settle open
product choices. For the first required cases follow the ticket kind in
`../../intake/references/examples.md`. Submit them with
`factory ticket draft <id> --session <session>` and run
`factory freeze <id> --before-build` before building or requesting approval
(`examples.md`). If a revision invalidates a frozen case, preserve it and
resolve intake before requesting a decision.

For high tier read `factory run show <id>`. Without a current `approved_plan`,
park for the exact plan (`escalate.md`). A later park or a change to the plan,
ticket, frozen lock or active intent needs a fresh request. Never infer approval
from an old answer. Follow the same path on `approval_required`.

Advance with `factory run advance <id> build --detail '<plan>' --session <session>`.
At high tier pass `approved_plan.plan` verbatim. On a fast resume
`factory begin <id> --session <session>` reuses that plan when advancing to build.
Follow the returned phase.
