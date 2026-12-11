# Proposal: make the judge reachable (owner decisions)

Evidence: `experiments/completion-audit/RESULTS.md` (H10). In 7 of 7 current-kernel trials and 36 of 47 r1 trials, no frozen example decided the verdict.

## H11, kernel-enforced example step (gate change, owner decision)

**Change.**
- `factory begin` classifies an ask as naming behaviour (an input and an outcome, where it is not a rename, docs or a refactor). For such an ask it returns `phase: example` and a `next` field that names the file to write.
- The guard refuses edits outside `.factory/` until `factory freeze` succeeds.
- `factory begin --no-example "<reason>"` opts out, and the opt-out is recorded in the run history.

**Theory.** Instructions in skill text are optional to the model, and a refused tool call is not. In r1, intake made the step part of the flow and examples were written in 40 of 47 trials. In the current fast lane they were written in 0 of 6.

**Prediction.**
- In at least 5 of 6 fast-lane container trials, `lock_before_edit` is true.
- In at least 4 of 6, `example_judged` is true.
- The median wall time grows by at most 3 minutes.
- **Falsified** if either count misses.

## H12, aim the change test and stop paying for the whole suite (kernel, no gate change)

**Change.**
- A jest change test runs as `npx jest <path>` from the nearest package that has a jest config.
- The whole-suite `checks.test` runs on the base once per run and is cached by base sha. Today it runs again on every verify.
- Setup prefers `pytest` over `npm test` when the repo has `pytest.ini`, `pyproject` `[tool.pytest]`, `setup.cfg` `[tool:pytest]` or `conftest.py` at the root, together with Python sources.

**Theory.** Inconclusive and red-on-base results come from the runner and the configuration, not from the change.

**Prediction (replay, no model).**
- On the 3 protonmail and 1 NodeBB h10 trees, the aimed command gives the agent's change test a pass or fail instead of inconclusive.
- On the ansible tree, the second verify skips the base whole-suite run.
- **Falsified** if any of these does not happen.

## What these do not settle

Reaching the judge is necessary, but it does not show a gain in correctness. In r1, 2 of the 3 decisive passes scored 0, because the example encoded the agent's own misreading. The correctness question needs a held-out A/B of baseline, the current factory and the factory with H11 and H12, on tasks where baseline is not already at ceiling.
