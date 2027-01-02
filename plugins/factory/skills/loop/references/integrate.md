# Integrate

The verified branch on the integration tip, with an open pull request against it.

## 1. Look

`<integration_branch>` here is seal's `report.into`: the integration branch, or the default branch when the
remote has no such branch. `git fetch origin <integration_branch>`. Pushed
before: `git rev-parse --verify origin/<branch>` succeeds. Base moved:
`git log --oneline HEAD..origin/<integration_branch>` is not empty.

## 2. Commit the factory records

Check `factory status --files` for the live state root. Review the ticket, examples and intent
there for private material, including the original request. Keep private records out of the PR.
If sharing required records is unresolved, hold that step and report the missing decision.
A linked checkout can have stale copies. Never stage another checkout's work on its behalf.
Confirm the run branch with `git branch --show-current`. Inspect the staged and
unstaged edits and any untracked files before rendering or staging. A mixed decision log,
partially staged target or unclear permission stays untouched for separate review.
Render approved intent only if needed. Review all content, including the rendered copy,
for scope and secrets. Leave private runtime files under `.factory/runs/` out of Git.

For an authorized local commit, name only reviewed files in `git add -- <paths>`.
Inspect `git diff --cached -- <paths>` and check `git diff -- <paths>` is empty.
If anything changed, stop and reconcile it. Use
`git commit --only -m "chore(factory): record ticket <id>" -- <paths>` with the
same exact files. Check the resulting commit and preserve other staged edits.
For a records-only request, return to the report here.

## 3. Base moved

- Not pushed: `git rebase origin/<integration_branch>`. Clean: `factory run advance <id> ground
  --session <session> --detail "base moved; rebased clean"` so it is verified again. Conflict:
  `git rebase --abort`, then advance to ground with `--detail "conflict with
  <integration_branch>: <files>"`.
- Pushed: never rebase or force. `git merge --no-edit origin/<integration_branch>`. Clean:
  `git push origin <branch>`, advance to ground with `--detail "base moved; merged in"`.
  Conflict: `git merge --abort`, advance to ground as for a rebase conflict.

## 4. Push and open the pull request (base unmoved)

Tier `medium` or `high` with commits a reviewer reads apart: invoke `factory:stack` instead.

1. `git push -u origin <branch>`, never to the default or integration branch. Rejected: read
   why, go to ground as in step 3.
2. `gh pr list --head <branch> --state open --json number,url`. None: `gh pr create --base
   <integration_branch> --head <branch> --title "<type>(<scope>): <ticket title>" --body-file -
   <<'FACTORY_PR_BODY'`, the body, then a line `FACTORY_PR_BODY`; one exists: `gh pr edit
   <number> --body-file -` the same way. Never a body in double quotes.
   When seal's `report.builds_on` names a ticket whose pull request is still open, `--base` is that
   ticket's branch and the body says so; merged: `gh pr edit <number> --base <integration_branch>`.
3. Body: what the change does, in one to three lines with no secrets or home paths, a blank line, then seal's
   `report.body` as it is: the numbered list, what was checked and the `Factory-` trailers, with nothing in it that
   GitHub acts on.
4. `gh pr checks <number>` once: `passing`, `pending` (fine) or `failing` (report it).

A push or `gh pr create` with no clear result: check `git ls-remote origin <branch>` and
`gh pr list --head <branch> --state all --json number,url,state`, and retry only what did not
happen.

Never merge a pull request yourself (no `gh pr merge`, no merge or push into the integration
branch); nothing goes to `main`. The one merge is `factory land`, which seal runs in a lane
on a bound verifier pass. Unattended it merges only through the PR (`factory land <id>
--session <session> --remote`; a plain land refuses with `remote_required`), when
`factory/verify` is green and `.factory/authority.toml` grants `merge_integration`; without the
grant it records merge-ready and waits for the director.

## Limited local approval

For an attended merge without a remote that the director limited to an exact
pair, pass `--expect-merge BRANCH HEAD INTO TIP` to seal or land. Use the
two branch names and full commit IDs from that decision. This restricts one
call. If the pair differs or the restriction cannot apply, preserve the work
and park for a fresh decision. Never retry with a broader scope.

## 5. Move on

`factory run advance <id> report --session <session> --detail "<pr url>; CI <state>"`.
