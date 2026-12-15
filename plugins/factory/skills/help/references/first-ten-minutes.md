# First ten minutes

1. From `factory diagnose`, at most four lines: languages and package managers; test and lint candidates with source file and line; factory installed and healthy; whether a harness deny rule or missing allow rule blocks factory or a check.
2. Ask to prove: the commands, seconds each, run on HEAD in the checkout when it matches HEAD (planted breaks restored after), else a scratch copy. Wait.
3. On yes, run `factory profile prove` (`--test` or `--lint` when the director named other commands). Report `recipe.commands`:
   - `broken` (exit 126/127, zero tests, missing script): say which and why.
   - `red` base (fails on HEAD): say so; the factory gates against that base.
4. Next step, one line: not installed -> `factory:setup` with the proven commands; installed with a broken command -> `factory:audit` kind `setup`; ready -> "Tell me what to build" (goes to `factory:start`).
5. Offer the audits in one line, without running them: setup, harness, instructions, comments, docs, deadcode. Each writes a git-ignored report under `.factory/audit/`.
