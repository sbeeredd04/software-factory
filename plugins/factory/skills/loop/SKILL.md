---
name: loop
description: >-
  Drives one ticket on the lane factory begin chose. Fast is edit, verify, seal, with a frozen example first when the ask names behaviour. Full adds
  a plan and frozen examples. High stops for a person before build. Use when factory:start
  hands over a ticket, or the director says "run the loop on X", "work on ticket X",
  "resume X", "continue the run", "keep going", "X is answered, carry on", "fix CI on X"
  or "address review comments on X". Not for writing a ticket (use factory:intake).
allowed-tools: >-
  Bash(factory *), Read, Grep, Glob, Write, Edit, Agent, Bash(date -u +%Y%m%dT%H%M%SZ),
  Bash(git status *), Bash(git status), Bash(git diff *), Bash(git diff), Bash(git log *),
  Bash(git show *), Bash(git branch *), Bash(git switch *), Bash(git checkout -b *),
  Bash(git add *), Bash(git commit *), Bash(git fetch *), Bash(git rev-parse *), Bash(git merge *),
  Bash(git push *), Bash(git rebase *), Bash(git restore --staged *), Bash(git ls-remote *),
  Bash(gh pr view *), Bash(gh pr list *), Bash(gh pr checks *), Bash(gh pr create *),
  Bash(gh pr edit *), Bash(gh pr comment *), Bash(gh pr diff *), Bash(gh run view *)
---

# Loop

You take the ticket `factory begin` opened and finish it with `factory verify` and
`factory seal`. The run record is the state machine. You change it only with `factory`
commands. Use the session id begin used.

Do not call `factory doctor`, `factory status`, `factory intent show`, `factory tier`,
`factory verify-lock` or `factory run verdict`. Begin, verify and seal already do that work.

## Lane

| Lane | You do | Factory calls after begin |
| --- | --- | --- |
| fast | example and freeze when the ask names behaviour, edit, verify, seal | freeze, verify, seal |
| full | plan, freeze examples, edit, verify, seal | freeze, advance to build, verify, seal |
| high | plan, then stop for a person | none until a person answers |

Fast plus begin is 3 ceremony calls, 4 with a frozen example. Full stays within 8, plus one reviewer when verify
says `reviewer` is `advisory`.

## Steps

1. **Fast, phase `build`.** Stay on the branch begin named. When the ask names behaviour
   (an input and what must happen), first write `.factory/tickets/<id>/examples/accept-<name>.<ext>`
   with a run line (`references/examples.md`) plus a `reject-` example only for an input this change
   starts refusing, else `NO_REJECT.md`. Run each and see it fail on the current code, then `factory freeze <id>`. Skip this for a rename, docs or refactor, and
   say so. Then make the change, and add or edit
   a test in the project's style that fails without it and passes with it; run it. Verify runs
   each test file the diff adds or edits on the base and on the change; with no such test it
   fails with `discriminate`. Read `git diff --cached` for secrets, then `git add <paths>`
   (never `.factory/`) and `git commit -m "<type>(<scope>): <what>"`. Then
   `factory verify <id> --session <session>`; phase `integrate` goes to
   `factory seal <id> --session <session>`. Read `references/build.md` for a
   `kind: bug` ticket (commit the reproduction first), a `kind: spike`, or any retry.
2. **Full, phase `plan`.** Read `references/plan.md`. Write the examples, `factory freeze <id>`,
   then `factory run advance <id> build --session <session>`. Then step 1.
3. **High, or `approval_required`.** Read `references/plan.md`. Do not build. Park with one
   question (`references/escalate.md`). The kernel refuses build until a person answers,
   and it does not proceed on a timeout.
4. **Read verify's JSON** whole, never through `head` or `tail`; the first key, `brief`, has
   the verdict and the next step. `pass` goes to seal. `fail` with phase `build`: name the root
   cause and fix it there, never masked by a guard, retry, swallowed error or clamp; commit,
   and verify again (`references/build.md` section 2). Do not weaken an example. `mismatch`, `environment` or phase `parked`: report the question from
   `factory run show <id>` and release the claim. When `reviewer` is
   `advisory`, run one `factory:reviewer` before seal, not in the background; a finding it
   files that comes back `blocking` puts the run back in build (`references/verify.md`).
5. **Seal.** With no remote, seal ends at `done`; it does not push or integrate. In a lane
   seal lands the run (`land` in its JSON): `done` means merged into the integration branch,
   phase `build` means the merged tree failed a check (`git merge <integration branch>` in the
   lane first so the failure shows there, then fix, commit, verify again), `parked`
   means a conflict. With a remote, the phase stays `integrate`; read `references/integrate.md` once.
6. **Continue.** After `done` or a park, run `factory next --session <session>` and work the
   ticket it names from step 1, with the same session (`references/report.md`, "Next ticket").
   Stop only when it returns `ticket: null`, or names a ticket you already handled whose
   phase has not changed; then give the final report.

## References

Read one only when its trigger holds.

- `references/plan.md`: phase `plan` (full or high lane).
- `references/examples.md`: writing an `accept-` or `reject-` example.
- `references/build.md`: a `kind: bug` or `kind: spike` ticket, or any retry after a fail.
- `references/verify.md`: a verify field the steps above do not cover.
- `references/integrate.md`: seal left the run in `integrate` with a remote.
- `references/ground.md`: "resume X", "X is answered, carry on", a moved base, or a run
  begin did not open.
- `references/feedback.md`: "fix CI on X" or "address review comments on X".
- `references/escalate.md`: before any park.
- `references/report.md`: after `done` or a park, and for the final report.

## Rules

- Every change to `.factory/` goes through a `factory` command. Read those files with Read.
- On `lease_expired`, claim again and retry once. On `claimed_by_other` or `exists` from begin
  or claim, another lane has the ticket: run `factory next --session <session>` and take its ticket.
- On `approval_required`, park. Do not retry build in a loop.
- Release the claim when you stop (`factory run release <id> --session <session>`), unless seal
  already released it (`not_claimed` is fine).
