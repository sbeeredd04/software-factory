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

Finish the ticket `factory begin` opened, with its session id. Change `.factory/` only through
`factory`. Skip `factory doctor`, `status`, `tier`, `verify-lock` and `run verdict`: begin,
verify and seal run them. What `.factory/intent/INTENT.md` rules wins over existing code: read it
before the first edit.

1. **Fast, phase `build`.** On begin's branch. Ask names behaviour (an input and what must
   happen): write and freeze an example first (`references/examples.md`); a rename, docs or
   refactor: skip it, say so. Change it, with a test in the project's style that fails
   without it (only docs: none; nobody can notice, such as a refactor: `references/verify.md`).
   `git add <paths>` (never `.factory/`), read `git diff --cached` for secrets, `git commit -m
   "<type>(<scope>): <what>"`, `factory verify <id> --session <session>`. `kind: bug`
   (reproduction committed first), `kind: spike` or any retry: `references/build.md`.
2. **Full, phase `plan`.** `references/plan.md`, write the examples, `factory freeze <id>`,
   `factory run advance <id> build --session <session>`, step 1.
3. **High, or `approval_required`.** `references/plan.md`; do not build. Park with one
   question (`references/escalate.md`); the kernel refuses build until a person answers.
4. **Verify's JSON**: read it whole, never through `head` or `tail`; `brief` leads.
   - `pass`: `reviewer` `advisory`: first the fresh `factory:reviewer` agents `brief` names, all in
     one message, not in the background, each given the ticket id, branch, base sha and tier from
     `factory run show <id>` and its part or `since`; then `factory review <id> --session <session>`
     (what blocks returns the run to build). After the review, `limits` `advisory`: one
     `factory:limits` with `limits_base` as its base, its list handled as `references/verify.md` says. Then seal.
   - `fail`, phase `build`: fix the named root cause, never with a guard, retry, swallowed
     error, clamp or weaker example; commit, verify again, only after a change
     (`references/build.md` section 2).
   - `mismatch`, `environment` or phase `parked`: report `factory run show <id>`'s question,
     release the claim.
   - Any other field: `references/verify.md`.
5. **Seal** (`factory seal <id> --session <session>`). In a lane, `land` `done` is merged;
   phase `build` is a merged-tree failure (`git merge <integration branch>` in the lane, fix,
   commit, verify); `parked` is a conflict. A remote leaves `integrate`:
   `references/integrate.md`.
6. **Continue.** Seal's `done`: say what is different now in one to three lines, then its `report.say` as it is, no
   list of your own; an open PR or a park: `references/report.md`. Then run `factory next --session <session>` and work its ticket
   from step 1. Stop at `ticket: null` or a ticket you handled whose phase did not change,
   then, after more than one, list each: phase, PR link and CI state, what it assumed, open question.
   An `offer` beside `ticket: null`: do what it says before you end.

"Resume X", "X is answered, carry on", a moved base or a run begin did not open:
`references/ground.md`. "Fix CI on X", "address review comments on X":
`references/feedback.md`. Before any park: `references/escalate.md`.

`claimed_by_other`: pass the name the message gives, if it gives one; else, as for `exists`, `factory next
--session <session>`, take its ticket. `approval_required`: park, never retry build. Stopping:
`factory run release <id> --session <session>` (`not_claimed` is fine).
