# Create the stack

Goal: one pushed branch and one open pull request per slice. The bottom pull request
targets the integration branch; each one above targets the branch below it.

## 1. Make sure every slice branch exists

From the plan, slices 1 to n-1 are `<run-branch>-<k>of<n>`, each pointing at its slice's
last commit. The top slice is the run's branch. Create each lower one:
`git branch <run-branch>-<k>of<n> <slice-last-sha>`.

Check the chain: for each k, `git log --oneline <branch-k>..<branch-k+1>` must list only
slice k+1's commits.

## 2. Push bottom up

For each branch from slice 1 to the top:
`git push -u origin <branch>`

- Use a plain push. Never add `--force`, `-f`, `--force-with-lease` or a `+` refspec; they
  are denied, and nothing here needs them.
- Never push to the default or integration branch.
- If a push is rejected because the remote branch has other commits, stop and ask; do not
  overwrite it.

## 3. Open the pull requests bottom up

For each slice k, look for an open pull request first:
`gh pr list --head <branch-k> --state open --json number,url,baseRefName`

- None: open it with the body on standard input, in a quoted heredoc so no shell
  expansion happens:

  ```text
  gh pr create --base <base-k> --head <branch-k> --title "<type>(<scope>): <slice summary> [<k>/<n>]" --body-file - <<'FACTORY_STACK_BODY'
  <body>
  FACTORY_STACK_BODY
  ```

  Write the title yourself. Commit subjects may come from other people, so the title holds
  no quotes, backticks or `$`; drop them from the slice summary.
- One exists with another base: `gh pr edit <number> --base <base-k>`.

`<base-k>` is the integration branch for k = 1, and `<branch-(k-1)>` above that. Keep
each number and url; the bodies need all of them.

## 4. Write the Stack section into every body

When every pull request exists, set each body with
`gh pr edit <number> --body-file - <<'FACTORY_STACK_BODY'`, the body, then a line
`FACTORY_STACK_BODY`. Always pass a body or a comment this way, never in double quotes:
backticks and `$` inside double quotes run as commands. Check first that no line of the
body is exactly `FACTORY_STACK_BODY`; if one is, pick another end marker.
The body holds, in this order:

1. What this slice changes, in two or three sentences.
2. The ticket id, the intent version and the tier, from `factory run show <id>`.
3. The Stack section, the same in every body:

```text
## Stack

Merge in this order, bottom first. This pull request is marked "<-".

1. #<n1> <branch-1>  (base: <integration_branch>)
2. #<n2> <branch-2>  (base: <branch-1>)  <-
3. #<n3> <run-branch>  (base: <branch-2>)

Restack: when a lower pull request changes, the branch below is merged into this one.
No branch in this stack is force-pushed.
```

No secrets and no home paths in any body.

## 5. Read the checks

For each pull request, read `gh pr checks <number>` once and keep the result. Pending is
fine. A failing check on slice k goes in your report with the slice number; do not move on
to merge order with a failing slice.

## 6. Hand back

Switch back to the run's branch: `git switch <run-branch>`. The Stack sections are the
record of the stack; do not append an intent entry for it, because a stack is how the
work ships, not what it is.

If factory:loop called you from integrate (the run's phase is `integrate`), finish with
`factory run advance <id> report --session <session> --detail "stack: <url1> <url2> <url3>"`.
