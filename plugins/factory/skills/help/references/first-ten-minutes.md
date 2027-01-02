# First ten minutes

1. From `factory diagnose`, at most four lines: languages and package managers; test and lint candidates with source file and line; factory installed and healthy; whether a harness deny rule or missing allow rule blocks factory or a check.
2. Ask for one proof on HEAD. Name the checks, timeout per invocation and results the new recipe would omit. Tests can rerun against up to six temporary faults. Explain that these are restored in the matching checkout, or tried in a scratch copy when it differs. Wait for consent.
3. Run `factory profile prove --timeout N` with the agreed limit. Keep discovery for an unchanged automatic selection. Use the agreed `--test` and `--lint` flags for a custom list. If the selection changes, get consent for the new scope first. Report `recipe.commands`:
   - `broken` (exit 126/127, zero tests, missing script): say which and why.
   - `red` base (fails on HEAD): say so; the factory gates against that base.
   - `proven` tells you the command runs. Read its note for skips or a past detection. For this run use `break_attempts` when present, otherwise the command's `break`. Distinguish a miss from a fault never tried. If every test skipped, look for an existing check that exercises the requested behavior.
4. Next step, one line: not installed -> `factory:setup` with the proven commands; installed with a broken command -> `factory:audit` kind `setup`; ready -> "Tell me what to build" (goes to `factory:start`).
5. Offer the audits in one line, without running them: setup, harness, instructions, comments, docs, deadcode. Each writes a git-ignored report under `.factory/audit/`.
