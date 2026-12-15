# Restack

Goal: every upper branch contains the current tip of the branch below it, pushed without
force, with its checks read.

## Why merge, not rebase

A rebase rewrites the upper branch, and pushing it needs a force push. The permission
profile denies force pushes (`git push --force`, `-f`, `--force-with-lease`, `+` refspecs)
and the factory guard denies them again. So you restack by merging the new base into each
upper branch. The history gets merge commits; the pull request diff against its base stays
the slice's own change. Do not try `git rebase --onto` on a pushed branch. For the same
reason, do not turn these pull requests into a GitHub native stack ("Create stack"): it
requires linear history, and its rebase tooling force-pushes.

## 1. Read the stack

1. Find any pull request of the stack: `gh pr list --head <branch> --state all --json number,url,state,baseRefName,headRefName`.
2. Read its body: `gh pr view <number> --json body,baseRefName,headRefName,state`. The
   Stack section lists every pull request in order.
3. For each pull request in the list, read `gh pr view <number> --json state,baseRefName,headRefName,mergedAt`.
4. `git fetch origin`.
5. While the run's branch is checked out, read the check commands once:
   `factory config get checks.test` and `factory config get checks.lint`.

If a lower pull request has merged, read `references/merge-order.md` section 2 first, then
come back here.

## 2. Merge each new base in, bottom up

Start at the lowest open pull request whose base moved, and go up one at a time. For the
pull request at slice k with base `<base-k>`:

1. Make sure your tree is clean: `git status --short`. Commit any `.factory/` record change
   on the run's branch first, as the loop's integrate step does.
2. `git switch <branch-k>`, then bring it level with its remote:
   `git merge --ff-only origin/<branch-k>`.
3. Merge the base in: `git merge --no-edit origin/<base-k>`.
4. Conflict: run `git merge --abort` and stop. Ask one question naming slice k, the
   conflicting files (from the merge output) and your recommended resolution. Leave every
   branch above k untouched. Unattended: park the run with that question
   (`../../loop/references/escalate.md`) instead of waiting.
5. Clean: run the project's check commands you read in section 1. A failing check stops
   the restack here; report it with the slice number and do not push.
6. Push: `git push origin <branch-k>`. A plain push works because the branch only gained
   commits.
7. Read `gh pr checks <number>` once and keep the result.

Then do the same for slice k+1, merging `origin/<branch-k>`, which you just pushed.
Stop at the top slice.

## 3. Report

Switch back to the run's branch: `git switch <run-branch>`. Comment once on the top pull
request, with the text on standard input in a quoted heredoc:

```text
gh pr comment <number> --body-file - <<'FACTORY_STACK_BODY'
Restacked on <short sha of the lowest changed base>: <slices merged>; checks: <summary>.
FACTORY_STACK_BODY
```

Report which slices were restacked, the check results, and anything that stopped you.
