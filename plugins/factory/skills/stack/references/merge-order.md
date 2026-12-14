# Merge order

Goal: the stack lands bottom first, and after each merge the next pull request targets
the integration branch and contains what just merged.

## 1. The order

Merge slice 1, then slice 2, and so on up to the top. Only the bottom open pull request
targets the integration branch, so only it is ready to merge. Merging a higher one first
would land it into the branch below, not into the integration branch.

You do not merge pull requests, and nothing goes to `main`. The only merge you make is
`factory land` into the integration branch, on a bound verifier pass with the director's
grant; merging a stack's pull requests belongs to the director or a merge module. When
asked for the order, give the Stack section's list, mark which pull request is next, and
name any slice whose checks are failing or pending.

## 2. After a lower pull request merges

Read the merged pull request: `gh pr view <number> --json state,mergedAt,baseRefName`.
It must show `MERGED`. Then, for the next pull request up (slice k+1):

1. Read its base: `gh pr view <number-k+1> --json baseRefName,state`.
2. If the base is still `<branch-k>`, retarget it:
   `gh pr edit <number-k+1> --base <integration_branch>`.
   Do this before anyone deletes `<branch-k>`, so the pull request never points at a
   missing branch. Do not rely on GitHub retargeting it for you.
3. If the base already is the integration branch, leave it. If the pull request is
   `CLOSED` (for example, GitHub closed it when its base branch was deleted), stop and
   report it with one question; do not open a new one on your own.
4. Restack from slice k+1 up, with `<integration_branch>` as slice k+1's new base. Read
   `references/restack.md` section 2.
   - A squash or rebase merge puts slice k's change on the integration branch under new
     commits. Merging the integration branch into `<branch-k+1>` usually resolves cleanly
     because both sides hold the same change. If it conflicts, abort and ask, as restack
     says.
5. Update the Stack section in every open body with
   `gh pr edit <number> --body-file - <<'FACTORY_STACK_BODY'`, the body, then a line
   `FACTORY_STACK_BODY`, as in `references/create.md` section 4: mark slice k merged, and
   show slice k+1's base as the integration branch.

## 3. Deleting merged branches

You never delete branches. A merged slice's branch can be deleted by the director or by
the repository's auto-delete setting once the next pull request has been retargeted.

## 4. When the whole stack has merged

Read each pull request's state once more and report: every number with its merge time,
and the final integration-branch commit (`git fetch origin` then
`git rev-parse origin/<integration_branch>`).
