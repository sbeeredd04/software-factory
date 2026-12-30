# Pull request feedback

"Fix CI on X" or "address review comments on X" (or PR #n): every failing check and comment is
fixed through the loop or answered with a reason.

## 1. Find the PR

From an id: `branch` from `factory run show <id>`, then `gh pr list --head <branch> --state open
--json number,url`. From a number: `gh pr view <n> --json number,url,headRefName,state`,
matching `headRefName` to a `branch` in `factory run list`. None open or merged: report, stop.

## 2. Read

`gh pr checks <n>`; for each failure `gh run view <run id> --log-failed`. `gh pr view <n>
--comments` and `gh pr diff <n>`.

## 3. Judge each comment

- A regression, a prerequisite or an in-scope correction belongs in the fix. Check related
  symptoms together after the repair. Keep all required review and release checks.
- For an unrelated pre-existing defect, cite the evidence and record it once for later.
  Escalate urgent risks. Follow the normal gate for any blocking finding.
- A numbered line of the body called wrong, by the director: `factory strike` (`factory:start`, step 5).
- New scope, against an active principle, or wrong about the code: reply in one or two lines,
  `gh pr comment <n> --body-file - <<'FACTORY_REPLY'`, the reply, then `FACTORY_REPLY`.
- New scope the reviewer insists on: one question to the director (`escalate.md`).

## 4. Fix through the loop

By the phase in `factory run show <id>`:

- `integrate`: `factory run claim <id> --session <session>`, then `factory run advance <id>
  ground --session <session> --detail "<accepted feedback, short>"`.
- `done`: hand factory:intake a follow-up ask and stop: ticket `<id>-fix-<k>` (first unused
  `k`), `after: [<id>]`, `source: "follow-up of <id>, PR #<n>"`, kind `bug` for a failing check
  or defect, the accepted feedback as detail. It builds on the same branch and PR.
- Other phases: add the feedback to the plan when it reaches build, and say so.

Nothing accepted and every comment answered: report that with the CI state, stop.
