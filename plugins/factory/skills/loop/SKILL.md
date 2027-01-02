---
name: loop
description: >-
  Finish one ticket on its assigned lane. Use when factory:start hands it over or
  the director says "run the loop on X", "work on ticket X", "resume X", "keep going",
  "continue the run", "X is answered, carry on", "fix CI on X" or "address review
  comments on X". Not for writing tickets (use factory:intake).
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

Use the ticket, phase and session from `factory begin`. Change `.factory/` only through
`factory`. Begin, verify and seal cover `doctor`, `status`, `tier`, `verify-lock` and
`run verdict`. Read `factory intent show` before editing. Active rules outrank existing code.
A linked worktree's copy of the record can be stale.

Treat `workflow_advice` as project experience. Apply it only to a matching decision.
It grants no authority. The current request and binding rules still govern the work.

- When limited to one ticket set `factory focus --ticket <goal> --session <session>`. Preserve
  that goal across prerequisites, claims and hook suggestions until the director changes it.
  On resume recover `factory focus --session <session>` and the assignment's acceptance check.
- For resumes, answers, moved bases or runs outside begin use `references/ground.md`.
  For CI fixes or review feedback use `references/feedback.md`. Before parking follow
  `references/escalate.md`. For long jobs, handoffs or side findings use `references/continuity.md`.
- For competing steps or changed decisions use `../../references/decision.md`. Check blocking
  prerequisites. Apply answers at the first dependent step and verify the result. Investigate
  shared causes once, retest each symptom and preserve reviews, regressions and urgent escalations.

1. **Fast, phase `build`.** Use begin's branch. Before state or boundary changes follow
   `../../references/design.md`. Freeze named examples on fresh fast builds (`references/examples.md`).
   Skip new examples for renames, docs and refactors and say so. For bugs, spikes and retries use
   `references/build.md`. Commit a bug reproduction after the freeze and before the fix.
   Follow project conventions and principle 8 in `../../references/principles.md`. Use clear
   names. Skip redundant comments. Preserve and recheck reasons and API docs.
   Add a project-style test that fails without the change and passes with it. Docs alone
   need none. For unchanged behaviour follow `references/verify.md`. For app-only results
   use `../../references/app-check.md`.
   Run `factory verify <id> --session <session>` on the working tree. Include
   new files in review. A draft pass covers only the checked change.
2. **Full, phase `plan`.** Follow `references/plan.md` through freeze and advance.
   In `build` use step 1 with the locked examples.
3. **High or `approval_required`.** Before building follow `references/plan.md` for exact
   plan approval. Park if missing. Never retry build on `approval_required`. For a pending
   `plan_request` follow `references/ground.md` step 6. Ordinary answers cannot approve plans.
4. **Verify.** Read the entire JSON and follow `brief`.
   - Read `feature_checks` for unmatched paths, skips and pending moves. For affected
     behavior inspect `factory feature evidence <id>` and the relevant owners. Resolve
     a missing check in scope or report the gap. Leave unrelated gaps for follow-up.
   - A repeated failure may include `improvement`. Compare the named examples and
     successful case if it helps this fix. Keep the ticket moving.
   - On pass with `advisory` review, dispatch all named fresh `factory:reviewer` agents in one
     foreground message. Give each begin's `ticket`, `branch`, `base_sha`, verify's `tier`,
     full `review_tree` and its part or `since`. Recover missing or stale metadata with
     `factory run show <id>`. Wait for all. On `stale_review` dispatch a fresh review of
     the current pass. Then run `factory review <id> --session <session>`. Blocking findings
     return to build. If reviewers are unavailable, follow `references/verify.md` instead.
     Never self-approve. Open findings and required approvals still block.
   - After the review, on `advisory` limits give one fresh `factory:limits` the `limits_base`.
     If unavailable, leave the list unrecorded. Follow `references/verify.md`.
   - On `fail` in `build` follow `references/build.md` section 2. Fix the root cause
     and verify the repair.
   - For `mismatch`, `environment` or `parked`, verify already parked the run. Take
     the question from `factory run show <id>` to step 6. Include the full
     `plan_request.plan` and affected paths for protected changes.
5. **Seal.** Only commit authorized ticket edits. Use `git add <paths>` excluding `.factory/`,
   inspect `git diff --cached` for secrets and keep unrelated edits out of the commit.
   Once a commit holds the cleared patch, run `factory seal <id> --session <session>`.
   For [limited local approval](references/integrate.md#limited-local-approval) carry the reviewed pair with `--expect-merge`.
   For remote `integrate` follow
   `references/integrate.md`. In a lane, `land` at `done` means merged, `parked` means
   conflict. On merged-tree failure (`build`) run `git merge <integration branch>` in
   the lane, fix, commit and verify again. A revised pair needs fresh approval when the director limited the merge.
6. **Continue.** For retries, parks, reruns, mismatches, `improvement`, repeated costs even
   on success or a verified replacement for a workaround, follow “Review the workflow” in
   `references/report.md` once before reporting, even after `done`. Use the reported ticket's
   ID, including a prerequisite. For `done` give the change in 1–3 lines by default, then `report.say`
   unchanged. For an open PR or park follow that file's numbered steps.
   On `claimed_by_other` relay any supplied name. After reporting or a claim conflict
   (including `exists`), run `factory next --session <session>`. Always append
   `--ticket <goal>` for one ticket.
   Report blockers. Follow an existing run's `reason` and resume its phase. Otherwise
   use `factory begin <id> --session <session>` without `--ask`.
   Stop on a repeated ticket with unchanged phase or `ticket: null` after following any
   `offer`. For multiple tickets follow “Final report” in `references/report.md`.
   On stopping, release any claim you still hold with `factory run release <id> --session <session>`.
   A `done` result from `seal` or `land` already released that ticket.
