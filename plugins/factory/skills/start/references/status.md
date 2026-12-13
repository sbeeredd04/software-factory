# Answer a status question

Read this when the ask only wants to know where things stand: "what's running", "status",
"what's parked", "what's next".

## Steps

1. Run `factory status`. It prints `{"line": "...", "unattended": true|false}`. Show the line as it is.
2. Run `factory run list`. It prints `{"runs": [...]}`, one record per ticket.
3. Show one row per run: ticket, phase, tier, attempts out of `budget.max_attempts`, and
   the branch.
4. For each run in `parked`, show its `question` in full. These wait on the developer.
5. If the developer asks about one ticket, run `factory run show <id>` and summarise its
   last few `history` events.
6. If the ask is about intent, run `factory intent show` and give the version and the count
   of pending entries.

## When the project is unhealthy

If `factory status` says the factory is not set up, or `factory doctor` reports `healthy: false`,
still answer, and change nothing:

1. Run `factory status` and show its line as it is.
2. List each doctor fault: its code, path and message.
3. Run `factory run list` only if `.factory/` exists. If it refuses, report the error.
4. Offer setup as your one question, for example "Set up the factory to fix these?".
   Do not invoke `factory:setup`, and do not run `factory setup` or `factory repair`.

## Keep it read-only

A status answer changes nothing. Do not claim, advance or create runs. If the developer
then asks for work, go back to step 1 of the skill with that new ask, kept verbatim.
