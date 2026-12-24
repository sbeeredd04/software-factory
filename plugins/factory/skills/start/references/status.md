# Answer a status question

Read-only: never claim, advance or create runs. If the director then asks for work, go to
step 1 of the skill with that ask, verbatim.

1. `factory status`: show its `state` as it is (`line` holds instructions for you).
2. `factory run list`: one row per run: ticket, phase, tier, attempts of
   `budget.max_attempts`, branch. Show each `parked` run's `question` in full.
3. One ticket asked about: `factory run show <id>`, summarise its last few `history` events.
4. Intent asked about: `factory intent show`, give the version and the pending count.
5. What was decided without the director: `factory assumed`, with `--since <day>` for a night or a
   week. Give each line with its ticket and number, those with `struck` last. A number that is
   wrong: `factory strike` (step 5 of the skill). How often the factory gets them wrong: `tally`.
6. What is left to do, or what could come next: `factory next --session <session>`, which only reads. With an `offer`, do
   what it says.

## Unhealthy project

`factory status` says not set up, or `factory doctor` reports `healthy: false`: still answer,
change nothing. Show the status line, each doctor fault (code, path, message), and
`factory run list` only if `.factory/` exists (report a refusal). Offer setup as your one
question ("Set up the factory to fix these?"); do not invoke `factory:setup`, `factory setup`
or `factory repair`.
