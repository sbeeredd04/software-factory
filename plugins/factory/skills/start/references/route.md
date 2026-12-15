# Find the ticket

Read when the ask does not plainly name new work: "the next ticket", "keep going", a parked
run, or a ticket that may be finished.

## Which ticket

1. A ticket id in the ask (a BMad story id, a folder name): use it.
2. None: Glob `.factory/tickets/*/ticket.md` and run `factory run list`; match only a plain
   match, such as "continue the parked run" with exactly one parked run.
3. "Pick up the next ticket", "keep going": `factory next --session <session>` and use its
   `ticket`; `null`: report its `reason` and stop.
4. Otherwise a new slug.

## A run that already exists

`factory run show <id>` (`not_found` is normal: begin creates the run).

- **Parked**: show its `question`. Answered: `factory run advance <id> ground --session
  <session> --answer "<their answer>"`, then begin again. Unanswered: report it and stop.
- **Done or closed**: more work is a new ticket with a new slug, except "fix CI on X" or
  "address review comments on X / PR #n", which go to `factory:loop` whatever the phase.
- **Verify returns `mismatch`**: someone changed frozen examples. Report the paths and stop;
  changing an example after freeze takes a new intent entry.
