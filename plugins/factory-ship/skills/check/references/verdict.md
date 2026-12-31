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

Start with the verdict and ticket. For a ship, link the pull request. For a hold,
name the cause and who can move it forward. Say whether the director needs to act.
Give the next check and one evidence link when available.

A queued or running job alone needs no director action. Name the job and the revision.
Keep a failed job, missing evidence and an outstanding review visible even while other
jobs run. A required reviewer need not be the director. Only ask for a decision the
director owns.

Include each blocking ID and its specific remedy once. Name any denied command and
what it needs. Keep the full evidence list for an audit request.

## 4. Stop

- Ship: say the change is ready to merge. Do not merge; merging belongs to the director
  or a merge module.
- Hold: stop after the report. The fixes are work for factory:loop, for example
  `factory run show <id>` to see where the run is, then the loop resumes it.
