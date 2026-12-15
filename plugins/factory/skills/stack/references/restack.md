# Restack

Goal: every upper branch contains the current tip of the branch below, pushed without force,
checks read. Merge, never rebase (see SKILL.md rule 1). Do not turn these into a GitHub native
stack ("Create stack"): its tooling force-pushes.

## 1. Read the stack

1. `gh pr list --head <branch> --state all --json number,url,state,baseRefName,headRefName`.
2. `gh pr view <number> --json body,baseRefName,headRefName,state`; its Stack section lists
   every pull request.
3. For each: `gh pr view <number> --json state,baseRefName,headRefName,mergedAt`.
4. `git fetch origin`; on the run's branch read `factory config get checks.test` and
   `factory config get checks.lint` once.

A lower pull request merged -> `references/merge-order.md` section 2 first.

## 2. Merge each new base in, bottom up

From the lowest open pull request whose base moved, for slice k with base `<base-k>`:

1. `git status --short` clean; commit any `.factory/` change on the run's branch first, as
   the loop's integrate step does.
2. `git switch <branch-k>`, then `git merge --ff-only origin/<branch-k>`.
3. `git merge --no-edit origin/<base-k>`.
4. Conflict -> `git merge --abort`, leave branches above k untouched, ask naming slice k, the
   conflicting files and your fix. Unattended: report it and stop (`../SKILL.md`, Stop and ask).
5. Clean -> run the check commands. A failure stops here: report the slice, do not push.
6. `git push origin <branch-k>`, then read `gh pr checks <number>` once.

Repeat for slice k+1 merging the `origin/<branch-k>` you just pushed, up to the top.

## 3. Report

`git switch <run-branch>`. Comment once on the top pull request:

```text
gh pr comment <number> --body-file - <<'FACTORY_STACK_BODY'
Restacked on <short sha of the lowest changed base>: <slices merged>; checks: <summary>.
FACTORY_STACK_BODY
```

Report slices restacked, check results, and anything that stopped you.
