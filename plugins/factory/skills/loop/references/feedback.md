# Pull request feedback

Read this when the ask is "fix CI on X" or "address review comments on X" (or on PR #n).
Goal: every failing check and every review comment on the run's pull request is either
fixed through the loop or answered with a reason.

## 1. Find the pull request

- From a ticket id: `factory run show <id>` gives `branch`; then
  `gh pr list --head <branch> --state open --json number,url`.
- From a PR number: `gh pr view <n> --json number,url,headRefName,state` and match
  `headRefName` to a run's `branch` in `factory run list`.
- No open pull request, or it is merged: report that and stop.

## 2. Read the feedback

- CI: `gh pr checks <n>`. For each failing check, read its log with
  `gh run view <run id> --log-failed` and note the failing test or step.
- Comments: `gh pr view <n> --comments` and `gh pr diff <n>`.

## 3. Judge each comment against the diff

- Accept: the comment names a real defect or a change inside the ticket's scope. It
  becomes part of the fix below.
- Decline: it asks for new scope, breaks an active principle, or is wrong about the code.
  Reply with the reason in one or two lines:
  `gh pr comment <n> --body-file - <<'FACTORY_REPLY'`, the reply, then `FACTORY_REPLY`.
- A comment you cannot settle alone (new scope the reviewer insists on) is an escalation:
  one question to the director (`escalate.md`).

## 4. Send the fix through the loop

Read the run's phase with `factory run show <id>`.

- `integrate`: `factory run claim <id> --session <session>`, then
  `factory run advance <id> ground --session <session> --detail "<accepted feedback,
  short>"`. Ground leads to plan and build, and verify checks the fix.
- `done` (the usual case; done has no way back): hand a follow-up ask to factory:intake,
  and stop here. The ask names a new ticket id `<id>-fix-<k>` (the first unused `k`), `after: [<id>]`,
  `source: "follow-up of <id>, PR #<n>"`, kind `bug` for a failing check or a defect,
  and the accepted feedback as the detail. Ground then builds it on the same branch, so
  the fix lands in the same pull request.
- Any other phase: the run is still in progress; add the feedback to your plan when it
  reaches build, and say so.

Nothing accepted and every comment answered: report that, with the CI state, and stop.
