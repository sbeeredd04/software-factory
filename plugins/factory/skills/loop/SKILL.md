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

Finish the ticket `factory begin` opened, with begin's session id. Change the run record only
through `factory`; read `.factory/` with Read. Skip `factory doctor`, `status`, `intent show`,
`tier`, `verify-lock` and `run verdict`: begin, verify and seal do that work.

1. **Fast, phase `build`.** On begin's branch. Ask names behaviour (an input and what must
   happen): write and freeze an example first (`references/examples.md`); a rename, docs or
   refactor: skip it and say so. Make the change with a test in the project's style that
   fails without it; run it. `git add <paths>` (never `.factory/`), read `git diff --cached`
   for secrets, `git commit -m "<type>(<scope>): <what>"`, `factory verify <id> --session
   <session>`. `kind: bug` (reproduction committed first), `kind: spike` or any retry:
   `references/build.md`.
2. **Full, phase `plan`.** `references/plan.md`, write the examples, `factory freeze <id>`,
   `factory run advance <id> build --session <session>`, step 1.
3. **High, or `approval_required`.** `references/plan.md`; do not build. Park with one
   question (`references/escalate.md`); the kernel refuses build until a person answers.
4. **Verify's JSON**, read whole, never through `head` or `tail`; `brief` has the verdict
   and next step.
   - `pass`: if `reviewer` is `advisory`, first one `factory:reviewer`, not in the
     background; a finding it files that comes back `blocking` returns the run to build.
     Then seal.
   - `fail`, phase `build`: name the root cause and fix it there, never with a guard, retry,
     swallowed error or clamp, never by weakening an example; commit, verify again
     (`references/build.md` section 2).
   - `mismatch`, `environment` or phase `parked`: report the question from
     `factory run show <id>`, release the claim.
   - Any other field: `references/verify.md`.
5. **Seal** (`factory seal <id> --session <session>`). No remote: `done`. In a lane, `land`
   says: `done` is merged into the integration branch; phase `build` is a merged-tree failure
   (`git merge <integration branch>` in the lane, fix, commit, verify); `parked` is a
   conflict. With a remote it stays `integrate`: `references/integrate.md`.
6. **Continue.** Seal's `done`: say its `report.summary` in one line; an open PR or a park:
   `references/report.md`. Then run `factory next --session <session>` and work its ticket
   from step 1. Stop at `ticket: null` or a ticket you handled whose phase did not change,
   then list every ticket you touched: phase, PR link and CI state, open question.

Other triggers: "resume X", "X is answered, carry on", a moved base or a run begin did not
open: `references/ground.md`. "Fix CI on X", "address review comments on X":
`references/feedback.md`. Before any park: `references/escalate.md`.

Rules: `lease_expired`: claim again, retry once. `claimed_by_other` or `exists`: `factory next
--session <session>`, take its ticket. `approval_required`: park, never retry build in a loop.
On stopping, `factory run release <id> --session <session>` unless seal released it
(`not_claimed` is fine).
