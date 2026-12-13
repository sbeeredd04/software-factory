# H7: frozen examples judge the change in every language

Written and committed before the change and before any run. Evidence: [loss-analysis](../loss-analysis/README.md).

## Observation (measured)

At LAB head 9190bd5, `verify_run._example_command` runs a frozen example only when:
- its first line starts with `# run:`; or
- it is a `.py` or `.sh` file, or is executable.

Go and TypeScript examples use `// run:`, so verify records them as "skipped: no runnable command".

Many of these examples also say "copy this file to <path>", because `go test` and jest only find tests inside the package tree, not under `.factory/`.

Replayed on the examples the hard51 factory trials wrote:
- 22 of 76 examples would be skipped;
- in 8 of the 32 trials with examples, every example would be skipped.

In protonmail Dq2jKc4, the agent ran its own copies of the frozen example and switched those copies to legacy timers. The hidden test failed in the same way the frozen example had (a 5000 ms timeout under modern fake timers).

## Theory

The factory's claim is that the spec, frozen before the code, judges the code. That only holds if verify executes the frozen example exactly as written.

If the kernel cannot run an example, two things follow:
1. The agent has to run a copy.
2. A copy is not covered by `examples.lock`, so it can be edited until it passes. This is the "correct once, then make it impossible" principle failing.

The fix moves the run into the kernel. `examples.lock` already protects the frozen file, and the kernel places that file where the language's runner finds it.

## Change under test

1. `_example_command` accepts `# run:`, `// run:` and `-- run:` on the first line.
2. An optional second line, `# at: <repo-relative path>` (or `// at:`), names where the runner expects the file. Verify copies the frozen bytes to that path in the base worktree and in the change tree, runs the command, and removes the copy. It refuses if the path already exists.
3. The intake examples reference documents both lines.

The change does not make an unrunnable example a failure. That would be a gate change, so it is a separate proposal and not part of this change.

## Predictions and falsifiers

- **P1 (deterministic, kernel tests).**
  - A `// run:` example with `// at:` placement runs on base and change, and is judged by `_judge_pair`.
  - A frozen example that fails on the change makes verify fail, even when the agent's copy passes.
  - An existing file at the `at:` path is never overwritten.
  - *Falsified if* any of these frozen examples fails on the finished kernel.
- **P2 (replay, no model).** Re-parse the 76 hard51 examples with the new `_example_command`.
  - At most 3 of 76 stay "no runnable command"; at LAB head the count is 22.
  - *Falsified if* more than 3 stay skipped.
- **P3 (container, tuning set, 3 trials).** Run the factory arm on the protonmail Dq2jKc4 task.
  - Verify's evidence holds an executed frozen-example item in at least 2 of 3 trials.
  - When the final patch fails the hidden tests, verify did not pass in that trial.
  - *Falsified if* the example item runs in at most 1 of 3 trials, or if verify passes on a patch that fails the hidden tests.
  - This is a tuning-set check, not a claim about the held-out set.
- **P4 (confirmatory, later).** The held-out set, run under a frozen protocol, is the only place a correctness claim against baseline and pstack can be made.

## Known limits

- An example that shares the code's misreading still passes. ansible WCNarye is that case, and this change does not address it.
- The effect size on this data is small: 1 of the 8 all-skipped trials failed.
