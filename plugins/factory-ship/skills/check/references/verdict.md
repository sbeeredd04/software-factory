# Judge and report

## 1. Write the bundle

Write the bundle with the Write tool to a file outside the repository and outside
`.factory/`, for example `<temp dir>/factory-ship-<id>.json`. Use one path per ticket and
overwrite it on each check.

## 2. Run the report

`factory-ship-report --input <file>`

It prints one JSON object:
`{"schema", "ticket", "verdict": "ship|hold", "items": [...], "blocking": [...]}`.
Each item is `{id, required, ok, detail, fix}`. The same bundle always gives the same
verdict.

- It exits 1 with `{"error": {"code": "invalid_bundle", ...}}` when the file is not one
  JSON object. Fix the bundle and run it again once. If it fails again, report the error.
- Do not edit the verdict. If an item looks wrong, check the evidence and rerun
  the report. For any PR-dependent item, gather the whole snapshot again per
  `gather.md`, including the final head check. Never mix observations from
  separate snapshots.

## 3. Report

Lead with one line: `Ship: <ticket>, pull request <url>.` or
`Hold: <ticket>, <n> blocking items.`

Then, for a hold, one line per blocking item, in the report's order:
`<id>: <detail>. Fix: <fix>.`

Then the evidence in short: phase and last verdict, PR commit and tree match, lock result, tier and its reasons,
check counts by bucket, mergeable state, review decision, unresolved threads, commits
behind. Name any command that was denied or failed and what it needs.

## 4. Stop

- Ship: say the change is ready to merge. Do not merge; merging belongs to the director
  or a merge module.
- Hold: stop after the report. The fixes are work for factory:loop, for example
  `factory run show <id>` to see where the run is, then the loop resumes it.
