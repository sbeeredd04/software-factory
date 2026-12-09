# H8: a frozen example verify cannot run is a fail, not a skip

Written and committed before the change and before any run. Owner decision: intent I26 (2026-12-08). Evidence: [example-languages](../example-languages/HYPOTHESIS.md), [p2-replay.json](../example-languages/p2-replay.json).

## Observation (measured)

`verify_run._frozen_examples` treats an example it has no command for in two ways:
- when no example in the folder is runnable, it returns no evidence at all (the folder is invisible to the verdict);
- when some are runnable, each unrunnable one becomes a `skipped` item, which does not change the verdict.

After H7, 6 of the 76 hard51 examples still have no command (P2 of H7): five Go tests saved as `.txt` with no run line, and one `.md` note. All six are named `accept-*`, `reject-*`, `accept_*` or `reject_*`. The one file in the 76 with another name (`run-examples.sh`) is runnable.

## Theory

An example is frozen so that it judges the code. A frozen example the kernel cannot run judges nothing, yet the run reads as if the spec had been checked. The verdict then rests on the agent's own tests, which is the loss mode in 6 of 13 analysed losses (wrong solution, no check signal).

Turning the silent skip into a `fail` makes the gap visible at verify instead of after seal. It cannot be fixed in build (`_check_refreeze` refuses changes to examples after intake), so the fail's detail names the file and says the way out is a new intent entry and intake.

## Change under test

- An *example* is a file in `examples/` whose name starts with `accept-`, `reject-`, `accept_` or `reject_`. `NO_REJECT.md` and any other file are not examples and are never failed for having no command.
- Each example with no runnable command becomes a `fail` item. Its check is the example's path, its command is empty, and its detail names the run-line forms and the way out.
- These items are emitted before any base worktree is built, so a folder with only unrunnable examples costs no worktree.
- Nothing else changes: runnable examples are judged as before, and the regression set (`regress.run_cases`) is out of scope.

## Predictions and falsifiers

- **P1 (deterministic, kernel tests, frozen examples of this ticket).**
  - A ticket with one runnable discriminating example and one unrunnable `accept-*.txt` example: verify passes before the change and fails after it, with a fail item naming the `.txt` file.
  - A ticket whose only examples are unrunnable, with a change test that fails on the base and passes on the change: verify passes before the change (the folder is invisible) and fails after it.
  - A runnable example beside `NO_REJECT.md` and a non-example helper file: verify passes after the change, with no fail item for either file.
  - *Falsified if* any of these frozen examples fails on the finished kernel.
- **P2 (no new false fails in this repository).** Every frozen ticket in this repository (13 at the time of writing, all `.py` examples) gets no new fail item from the rule.
  - *Falsified if* any frozen example here is flagged.
- **P3 (replay, descriptive).** Applying the rule to the 76 hard51 examples flags exactly the 6 files listed in H7's P2 and no other file. This is computed from data already in hand, so it checks the rule's wording, not its effect.

## Known limits

- A fail the builder cannot fix costs a verify attempt before it parks. A freeze-time refusal of unrunnable examples would catch this at intake, where it can be fixed. That is a separate owner proposal, not part of this change.
- A file named like an example that is truly a fixture (for example `accept-input.json` read by `accept-run.sh`) will now fail. The rule assumes fixtures carry another name; the intake reference must say so.
