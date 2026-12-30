# Merge order

## 1. The order

Bottom first: only the bottom open pull request targets the integration branch, so only it is
ready. You merge no pull request and nothing goes to `main`; your only merge is `factory land`
into the integration branch, on a bound verifier pass with the director's grant. Asked for the
order -> give the Stack list, mark the next one, and name any slice with failing or pending
checks.

## 2. After a lower pull request merges

`gh pr view <number> --json state,mergedAt,baseRefName` must show `MERGED`. Then for slice
k+1:

1. `gh pr view <number-k+1> --json baseRefName,state`.
2. Base still `<branch-k>` -> `gh pr edit <number-k+1> --base <integration_branch>` before
   anyone deletes `<branch-k>`; do not rely on GitHub retargeting it. Already the integration
   branch -> leave it. `CLOSED` -> stop and report with one question; open no new one.
3. Restack from slice k+1 up with `<integration_branch>` as its base
   (`references/restack.md` section 2). After a squash or rebase merge this usually merges
   cleanly; a conflict -> abort and ask.
4. Update every open body as in `references/create.md` section 4: slice k merged, slice k+1's
   base the integration branch.

You never delete branches.

## 3. When the whole stack has merged

Re-read each state; report every number with its merge time and the final commit:
`git fetch origin` then `git rev-parse origin/<integration_branch>`.
