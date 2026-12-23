# Gather

Read only this; open a source file only to cite a line a repeat points at.

1. `factory status` says not set up -> stop, hand back to factory:start.
2. `factory intent show`: keep `active[]` entries with `type` `lesson` (`id`, `text`: your
   main input) and active `principle` entries, so you do not propose an existing one.
3. `factory run list`, then `factory run show <id>` any run with `attempts` above 0,
   `phase` `parked` or a park in its history, a `rerun` event, or a `verdict` event with
   `mismatch`, `environment` or `fail`. From its `history` read `verdict` evidence (which
   check failed, how), any park's `question` and the director's `answer`.
4. `factory assumed`: a line with `struck` is a pick the director took back, with the rule that holds
   instead. Picks struck on one subject in two runs are a repeat; so is a struck pick that names an
   entry (`tally`, `on_entries`): that entry is read wrongly or says too little.
5. `factory config get checks.test` and `factory config get checks.lint`: keep both lists.
