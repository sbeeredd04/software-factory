# Integrate

Goal: the verified branch sits cleanly on the integration branch, with an open pull
request against it.

## 1. Bring the branch up to date

1. Read `integration_branch` with `factory config get run.integration_branch`.
2. `git fetch origin <integration_branch>`.
3. Check whether the branch was pushed before: `git rev-parse --verify origin/<branch>`
   (it fails when the branch has never been pushed).
4. Check whether the base moved: `git log --oneline HEAD..origin/<integration_branch>`.
   Empty output means the branch already contains the integration tip.

## 2. Commit the factory records

The ticket, its frozen examples, the intent record and the run record are tracked
(ARCHITECTURE.md AD-5), and the pull request must carry them. Intake leaves the ticket and intent
uncommitted, and the kernel rewrites the run record on every `factory run` call, which
leaves the tree dirty and blocks a rebase. Before you rebase or push, commit them together
on the run's branch:

1. Run `factory intent render`, so `INTENT.md` matches the log, then
   `git status --short .factory/tickets/<id> .factory/intent .factory/runs/<id>.json`.
   Empty output means nothing to commit; go to section 3.
2. `git add .factory/tickets/<id> .factory/intent/log.jsonl .factory/intent/INTENT.md .factory/runs/<id>.json`
3. Run `git diff --cached` and check it for secrets as `build.md` step 3 says; unstage
   with `git restore --staged <path>` and remove any you find.
4. `git commit -m "chore(factory): record ticket and run <id>"`

Never add `.factory/runs/<id>.lock`; it is ignored. The record changes again after this
commit; the next integrate or the director's merge carries that.

## 3. Rebase when the base moved

- Not pushed yet: `git rebase origin/<integration_branch>`.
  - Clean: verified work changed under you, so go back through the loop:
    `factory run advance <id> ground --session <session> --detail "base moved; rebased clean"`.
    Ground leads to plan and build, and the change is verified again on the new base.
  - Conflict: `git rebase --abort`, then
    `factory run advance <id> ground --session <session> --detail "conflict with <integration_branch>: <files>"`.
- Already pushed: never rebase or force. Merge the base in, as land does:
  `git merge --no-edit origin/<integration_branch>`.
  - Clean: `git push origin <branch>` (a plain push), then
    `factory run advance <id> ground --session <session> --detail "base moved; merged in"`, so
    the change is verified again on the new base.
  - Conflict: `git merge --abort`, then advance to ground as for a rebase conflict.

## 4. Push and open or update the pull request

Only when the base did not move. When the change is too large to review in one go (tier
`medium` or `high` with commits that split into parts a reviewer reads apart), invoke
`factory:stack` instead of the steps below; it opens the stack and advances the run.

1. `git push -u origin <branch>`. Never push to the default or integration branch.
   If the push is rejected, read the reason, and go to ground as in step 3.
2. Look for an open pull request: `gh pr list --head <branch> --state open --json number,url`.
3. None: `gh pr create --base <integration_branch> --head <branch> --title "<type>(<scope>): <ticket title>" --body-file - <<'FACTORY_PR_BODY'`,
   the body, then a line `FACTORY_PR_BODY`. One exists: `gh pr edit <number> --body-file -` the
   same way. Never pass a body in double quotes: backticks and `$` there run as commands.
4. The body states the ticket id, the intent version, the tier, the verdict evidence in
   short, and what the change does. No secrets, no home paths. End it with the two lines of
   seal's `report.trailers` (`Factory-Verify`, `Factory-Feature`), as they are.
5. Read `gh pr checks <number>` once and keep the CI state as evidence: `passing` (all
   checks pass), `pending` (any still running) or `failing` (any failed). Pending is fine;
   failing goes in the report.

If a push or `gh pr create` gave no clear result (a timeout, or an error that does not
say whether it worked), check before you retry, so you never push twice or open a second
pull request: `git ls-remote origin <branch>` shows whether the branch is there and at
which sha, and `gh pr list --head <branch> --state all --json number,url,state` shows
whether the pull request exists. Retry only the part that did not happen.

You never merge a pull request yourself (no `gh pr merge`, no git merge or push into the
integration branch), and nothing ever goes to `main`. The one merge you make is
`factory land`, which seal runs in a lane: it merges into the integration branch only on a
bound verifier pass. Unattended, it merges only through the pull request (`factory land
<id> --session <session> --remote`; seal takes that path itself, and a plain land refuses with
`remote_required`), and only when `factory/verify` is green and the director granted
`merge_integration` in `.factory/authority.toml`. Without the grant it records merge-ready
and the run waits for the director.

## 5. Move on

Branch on the integration tip, pushed, pull request open:
`factory run advance <id> report --session <session> --detail "<pr url>; CI <state>"`
