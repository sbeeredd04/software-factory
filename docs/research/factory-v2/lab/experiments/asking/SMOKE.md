# H21 smoke: does the simulated-user loop work in every arm?

Committed before the run. Mechanism check only; no claim about any arm is drawn from it.

## Run

Tasks ferry-group and hive-export at L0, arms baseline, factory, pstack and pocock, 1 trial each
(8 trials), `claude-sonnet-5-5`, `--open-bash`, `--max-budget-usd 3`, `--timeout 1800`.

## Pass (all must hold before H21 is pre-registered)

1. Every row is valid and graded.
2. At least one row has `rounds` above 1, and that row's resumed session reuses the first session id.
3. Every row records a cost.
4. For each arm, read the final message of round 1: if it asked something in a form the parser
   missed (for example a parked question with no `?` line, or a denied AskUserQuestion), the
   parser is fixed before H21.

## Known open points it should settle

- Whether a resumed `-p` run reports cost, turns and tokens for the whole session or only the round.
- Whether the factory arm, under `FACTORY_UNATTENDED=1`, states its parked question as a `?` line.
