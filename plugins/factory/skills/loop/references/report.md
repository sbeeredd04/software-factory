# Report

Keep the assigned outcome first. For side findings follow `continuity.md` and give
one short reference outside `report.say`. State any missing checks and uncollected jobs.

## Review the workflow

For a retry, park, rerun, mismatch or verify's `improvement`, run
`factory improve --brief --ticket <id>` once. Require this ticket in `examples`,
an unresolved case (`unknown` or `still_failing` above zero) and a passing
`comparison`. Compare the evidence before attributing both failures to one cause.

Also consider successful tickets. Use evidence already at hand. Look for the same
optional step wasting time or attention on independent tasks, or a confirmed native
capability duplicating a workaround here. A version bump alone proves neither.

For one new shared cause or redundant step, run `factory improve --review` yourself.
Check relevant guidance and what withdrawing it would expose. Invoke `factory:improve`
with the evidence, review and session for a focused, read-only assessment. Let it propose
a comparison if warranted. Skip repeats without new evidence. Keep the ticket moving
if unavailable. Leave trials and changes for separate authorization.

Keep any decision outside `report.say`. For an actionable recurring failure cite the
check, both examples and comparison once. Resume loop step 6, Continue, after `done`.
Only an open PR or a parked run needs the numbered steps below.

## 1. Report

If the goal is waiting, lead with the cause, who can act and the next check. Use the
specific `wait` when available. Say whether the director needs to do anything.
Otherwise lead with the outcome. Default to one short message. Use the current
request for detail before a personal default. Keep the checks and decisions below
in either case.

- What is different now for the people who use it and how to see it, in one to three lines.
- "Pull request open: <link>" and its CI state (`passing`, `pending`, `failing`) from `gh pr checks <number>`. Say merged
  only when seal's or land's JSON has `landed: true` or `gh pr view <number> --json state` says `MERGED`.
- Seal's `report.say` as it is, once: what was checked and what was not, the numbered list, the branch. Nobody was asked, so
  the list is where the director can object: a number they call wrong is struck (`factory:start`, step 5).
- Show the director any conflicting sources, parked question and full pending plan
  privately (`escalate.md`). In shared updates say only which decisions remain open.

Leave out what they agreed to before, what stayed as it was, tier, attempts and the factory's own records.

## 2. One lesson for a hard run

Defer the lesson while a plan request or its approval is in use. Adding active
intent changes the scope that the director reviewed. Also defer if the live checkout
is unclear or either intent file has staged work, unrelated edits or a private entry
that rendering could expose. Preserve the earlier records and finish the report.

Hard: `attempts` above 0, phase `parked`, a `rerun` event, or a `mismatch` verdict. Unless an
active `lesson` in `factory intent show` already starts with `<id>:` and says the same:
`factory intent append --type lesson --source event --text "<id>: <what happened>. Next time:
<what to do>."`, then `factory intent render`. One line, no quotes, backticks or `$`; name the
check, file or cause.

## 3. Close

- Phase `report`: `factory run advance <id> done --session <session> --detail "<pr url>"`.
- If you still hold the claim, run `factory run release <id> --session <session>`.
- Reporting leaves the index and local decisions in place. If the owner separately
  authorized a records commit, use [the project records step](integrate.md#2-commit-the-factory-records)
  on the run branch. Push only with permission covering those commits and the destination.
  Verify the remote tip before reporting publication.

## Final report

Give each ticket's phase, PR link, CI state and assumptions (`factory assumed`).
For a park say which ticket needs a decision. Keep the question and plan private.
After compaction use `factory run list` and keep runs with a `claimed` event for your session.
