# Find the ticket

Read this when the ask does not name a new piece of work plainly: "the next ticket", "keep
going", a parked run, or a ticket that may already be finished.

## Which ticket

1. Look for a ticket id in the ask, such as a BMad story id or a folder name.
2. If there is none, list `.factory/tickets/` with Glob (`.factory/tickets/*/ticket.md`)
   and run `factory run list`. Match the ask to a ticket only when the match is plain,
   for example "continue the parked run" with exactly one parked run.
3. Words like "pick up the next ticket" or "keep going": run
   `factory next --session <session>`. It prints `{"ticket": <id or null>, "reason"}`.
   Use the ticket id it names. `null` means nothing is workable; report the `reason` and stop.
4. Otherwise make a new slug, as the skill says.

## A run that already exists

Run `factory run show <id>`. An error with code `not_found` is normal: begin creates the run.

- **Parked.** Show its `question`. Once the director has answered, run
  `factory run advance <id> ground --session <session> --answer "<their answer>"`, then begin
  again; it moves the run back to `build`. Without an answer, report the question and stop.
- **Done or closed.** The run is finished. More work on it is a new ticket with a new slug.
  Exception: "fix CI on X" or "address review comments on X / PR #n" goes to `factory:loop`
  with the ticket id or PR number, whatever the phase.
- **Frozen examples changed.** When verify returns `mismatch`, someone changed frozen
  examples. Report the mismatched paths and stop; changing an example after freeze takes a new
  intent entry (ARCHITECTURE.md AD-7).
