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

When the director limits work to one ticket, set `factory focus --ticket <goal> --session <session>`
on the existing goal. Keep that ID while working on prerequisites. On resume, read
`factory focus --session <session>` and recover the acceptance check from the assignment.
Use step 6 even when a hook suggests other work. Only the director can open the rest of the queue.
For long jobs, handoffs and side findings follow `references/continuity.md`.
For competing next steps or a changed decision, use `../../references/decision.md`.
Check the prerequisite that blocks the requested outcome. Apply an answer at the
first dependent step and check the result before treating the issue as resolved.
Investigate a shared cause once and retest each symptom.
Keep required reviews, regressions and urgent escalations on their usual path.

1. **Fast, phase `build`.** On begin's branch. For state or boundary changes follow
   `../../references/design.md` before implementation. For named behaviour use
   `references/examples.md` first. For a rename, docs or refactor skip a new fast
   example and say so. Follow project conventions and principle 8 in `../../references/principles.md`.
   In code you touch, use clear names. Skip comments that repeat the code. Keep and recheck
   reasons and API docs.
   Make the change with a test in the project's style that fails
   without it (only docs: none; nobody can notice, such as a refactor: `references/verify.md`).
   `git add <paths>` (never `.factory/`), read `git diff --cached` for secrets, `git commit -m
   "<type>(<scope>): <what>"`, `factory verify <id> --session <session>`. `kind: bug`
   (reproduction committed first), `kind: spike` or any retry: `references/build.md`.
2. **Full, phase `plan`.** Follow `references/plan.md` through the freeze and advance.
   Once in `build`, use step 1 with the locked examples.
3. **High, or `approval_required`.** Follow `references/plan.md` for the exact plan.
   Park if approval is missing. For a pending `plan_request` use
   `references/ground.md` step 6. An ordinary answer cannot approve a plan.
4. **Verify's JSON**: read it whole, never through `head` or `tail`; `brief` leads.
   - `pass`: `reviewer` `advisory`: if unavailable, follow `references/verify.md` for a missing
     independent review. Otherwise first the fresh `factory:reviewer` agents `brief` names, all in
     one message, not in the background, each given the ticket id, branch, base sha and tier from
     `factory run show <id>` and its part or `since`; then `factory review <id> --session <session>`
     (what blocks returns the run to build). After the review, `limits` `advisory`: one
     `factory:limits` with `limits_base` as its base, its list handled as `references/verify.md` says. Then seal.
   - `fail`, phase `build`: fix the named root cause, never with a guard, retry, swallowed
     error, clamp or weaker example; commit, verify again, only after a change
     (`references/build.md` section 2).
   - `mismatch`, `environment` or phase `parked`: go to step 6 with the question
     from `factory run show <id>`. For a protected change include the full
     `plan_request.plan` and affected paths. Verify already parked the run.
   - Any other field: `references/verify.md`.
5. **Seal** (`factory seal <id> --session <session>`). In a lane, `land` `done` is merged;
   phase `build` is a merged-tree failure (`git merge <integration branch>` in the lane, fix,
   commit, verify); `parked` is a conflict. A remote leaves `integrate`:
   `references/integrate.md`.
6. **Continue.** Before reporting a ticket with retries, a park, a rerun or a mismatch,
   follow “A recurring check” in `references/report.md` once, even after `done`. Use the
   ticket being reported, which may be a prerequisite. For `done`, say what changed in
   one to three lines, then give `report.say` unchanged. For an open PR or a park follow
   the numbered steps in `references/report.md`. Then run `factory next --session <session>`.
   For a one-ticket request append `--ticket <goal>` to the same call every time. Keep that
   scope on claim conflicts and after a resume. Report any blocker. For any ticket without a run
   use `factory begin <id> --session <session>` without `--ask`. For an existing run follow
   its `reason` and resume its phase. Stop at `ticket: null` or a ticket you handled whose phase did not change,
   then, after more than one, list each: phase, PR link and CI state, what it assumed, open question.
   An `offer` beside `ticket: null`: do what it says before you end.

"Resume X", "X is answered, carry on", a moved base or a run begin did not open:
`references/ground.md`. "Fix CI on X", "address review comments on X":
`references/feedback.md`. Before any park: `references/escalate.md`.

`claimed_by_other`: pass the name the message gives, if it gives one; else, as for `exists`, use
the selection in step 6. `approval_required`: park, never retry build. Stopping:
`factory run release <id> --session <session>` (`not_claimed` is fine).
