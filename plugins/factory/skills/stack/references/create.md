# Create the stack

Goal: one pushed branch and one open pull request per slice.

## 1. Make every slice branch

For slices 1 to n-1: `git branch <run-branch>-<k>of<n> <slice-last-sha>`. The top slice is the
run's branch. Check: `git log --oneline <branch-k>..<branch-k+1>` lists only slice k+1's commits.

## 2. Push bottom up

`git push -u origin <branch>` for each, slice 1 first. Never push to the default or
integration branch. Rejected because the remote has other commits -> stop and ask; never
overwrite it.

## 3. Open the pull requests bottom up

`<base-k>` is the integration branch for k = 1, else `<branch-(k-1)>`. For each k:
`gh pr list --head <branch-k> --state open --json number,url,baseRefName`

- None: open it, body on standard input in a quoted heredoc:

  ```text
  gh pr create --base <base-k> --head <branch-k> --title "<type>(<scope>): <slice summary> [<k>/<n>]" --body-file - <<'FACTORY_STACK_BODY'
  <body>
  FACTORY_STACK_BODY
  ```

  Write the title yourself with no quotes, backticks or `$`.
- One exists with another base: `gh pr edit <number> --base <base-k>`.

## 4. Write the Stack section into every body

Once all exist, set each body with `gh pr edit <number> --body-file - <<'FACTORY_STACK_BODY'`,
the body, then a line `FACTORY_STACK_BODY`. Pass every body or comment this way, never in
double quotes (backticks and `$` would run). A body line exactly `FACTORY_STACK_BODY` -> pick
another end marker. No secrets and no home paths. The body holds, in order:

1. What this slice changes, two or three sentences.
2. In the top one, the run's branch: what the run assumed, the limits it adds and the earlier tests
   it overturns, a line each, from `report.assumptions`, `report.limits` and `report.overturned`
   in the run's `report` event, in plain words: no
   `@name`, `#number` or link, which GitHub would act on.
3. The ticket id, intent version and tier, from `factory run show <id>`.
4. The Stack section, the same in every body:

```text
## Stack

Merge in this order, bottom first. This pull request is marked "<-".

1. #<n1> <branch-1>  (base: <integration_branch>)
2. #<n2> <branch-2>  (base: <branch-1>)  <-
3. #<n3> <run-branch>  (base: <branch-2>)

Restack: when a lower pull request changes, the branch below is merged into this one.
No branch in this stack is force-pushed.
```

## 5. Read the checks

`gh pr checks <number>` once per pull request. Pending is fine. A failing slice goes in your
report with its number; do not move on to merge order with it.

## 6. Hand back

`git switch <run-branch>`. Append no intent entry. Called from integrate -> hand back as in SKILL.md.
