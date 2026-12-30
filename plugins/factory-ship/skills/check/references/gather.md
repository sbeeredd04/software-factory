# Gather the evidence

Goal: one JSON object, the bundle, built only from command output. Copy each output in
as it came back. Do not summarise, fix or drop fields; the report decides.

## Bundle keys and where each comes from

| Key | Command | What to store |
| --- | --- | --- |
| `integration_branch` | `factory config get run.integration_branch` | the `value` string |
| `run` | `factory run show <id>` | the whole object |
| `verify_lock` | `factory verify-lock <id>` | the whole object, an `error` object included |
| `tier` | `factory tier <id>` | the whole object |
| `pr` | `gh pr view <number> --json number,url,state,isDraft,baseRefName,headRefName,headRefOid,mergeable,reviewDecision` | the object, or `null` with no pull request |
| `revision` | `git log -1 --format='{"head":"%H","tree":"%T"}' refs/remotes/origin/<run.branch> --` | the whole JSON object after the fetch below |
| `checks` | `gh pr checks <number> --json name,state,bucket` | the list; `[]` when none are reported, which holds |
| `review_threads` | the GraphQL query below | the list of thread nodes |
| `behind` | `git log --oneline <revision.head>..refs/remotes/origin/<integration_branch> --` | the number of lines, as an integer |

## Notes per command

- **Run `factory tier <id>` first**, then `factory run show <id>` again and store that
  copy as `run`, so the record's tier matches the tier object. `factory tier` reads the
  diff from the run's `base_sha` and stores the higher tier; it never lowers one. The
  tier is reported to the director; it does not decide the verdict.
- **`factory verify-lock`** exits 1 with `{"error": ...}` when the ticket has no lock.
  Store that object; the report treats it as failing.
- **`gh pr checks`** exits 8 while checks are pending and 1 when one failed. The JSON is
  still the evidence; store it. If it prints no JSON because no checks exist, store `[]`.
  The report holds on an empty list: right after a push, GitHub may not have registered
  the checks yet.
- **Revision and behind count.** Read `pr` before collecting checks and threads.
  Run `git fetch origin <integration_branch> <run.branch>`, then collect `revision`
  from the fetched branch. Quote each ref as one argument. Use its full commit ID
  for the behind count. Count output lines only on success. Omit both fields on a
  failed fetch or revision lookup. Omit `behind` if the range query fails.
- Finally repeat `gh pr view <number> --json headRefOid`. If that fails or the
  head changed during collection, discard the snapshot and gather once more.
  If still unstable, omit `revision` and name the failure.
- The reporter compares `pr.headRefOid` with `revision.head`, and `revision.tree`
  with the last verdict's `detail.binding.tree`. Use full, nonzero lowercase Git
  object IDs of the same length (40 or 64 hex digits). Copy both observations
  independently. The verdict's `binding.head` can predate the verified edits.
  A reword with the same tree needs a fresh observation of the new commit.
  A missing tree or a different tree holds, even for tracked metadata changes.
  Older bundles without these fields hold on `verify_pass`. Gather them again.
  The output remains schema 1. Check the verdict in the JSON.

## Review threads

`gh pr view` has no review-thread field, so read them through GraphQL.

1. `gh repo view --json owner,name` gives the owner login and the repository name.
2. Run:

```text
gh api graphql -F owner=<owner> -F repo=<name> -F number=<number> -f query='query($owner: String!, $repo: String!, $number: Int!) { repository(owner: $owner, name: $repo) { pullRequest(number: $number) { reviewThreads(first: 100) { nodes { isResolved path } pageInfo { hasNextPage } } } } }'
```

3. Store `data.repository.pullRequest.reviewThreads.nodes` as `review_threads`.
4. If `pageInfo.hasNextPage` is true, append
   `{"isResolved": false, "path": "more than 100 threads; not all were read"}` so the
   report holds instead of passing on partial data.
5. If the query is denied or fails, leave `review_threads` out and name the failure in
   the report.

## Example bundle

```json
{
  "integration_branch": "dev",
  "run": {"ticket": "T-12", "branch": "feat/t-12", "phase": "report", "tier": "low", "history": [
    {"event": "verdict", "detail": {"verdict": "pass", "binding": {
      "head": "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa",
      "tree": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"}}}]},
  "verify_lock": {"ok": true, "mismatches": []},
  "tier": {"tier": "low", "computed": "low", "reasons": []},
  "pr": {"number": 7, "state": "OPEN", "isDraft": false, "baseRefName": "dev",
         "headRefName": "feat/t-12", "headRefOid": "cccccccccccccccccccccccccccccccccccccccc",
         "mergeable": "MERGEABLE", "reviewDecision": ""},
  "revision": {"head": "cccccccccccccccccccccccccccccccccccccccc",
               "tree": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"},
  "checks": [{"name": "tests", "state": "SUCCESS", "bucket": "pass"}],
  "review_threads": [],
  "behind": 0
}
```

Store the full `run` object from `factory run show`; the history above is shortened.

Next: `verdict.md`.
