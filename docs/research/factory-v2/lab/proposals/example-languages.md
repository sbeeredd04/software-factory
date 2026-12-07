# Proposal: frozen examples judge in every language (H7)

Status: implemented on feat/factory-lab-losses and committed. `factory verify` parked the run at tier high, so it waits for the owner.

Hypothesis and falsifiers: [H7](../experiments/example-languages/HYPOTHESIS.md). Evidence: [loss analysis](../experiments/loss-analysis/README.md).

## Change

- **New module `example_files.py`:**
  - `run:` lines are read with `#`, `//` or `--` markers;
  - an optional second line, `at: <path>`, gives where the runner expects the file;
  - a context manager places the frozen bytes there for one run and then removes them.
- **`verify_run._frozen_examples` and `regress.run_cases`:** run the example through `run_example`. A file that already exists at the `at:` path is never overwritten, and the example is reported as `error`.
- **Intake `references/examples.md`:** documents the markers, `at:` and real file extensions.

## Results so far

- **P1:** the three frozen examples fail on LAB head 9190bd5 and pass on the change. At 9190bd5 the frozen example is absent from verify's evidence, and the verdict says "no frozen example". `scripts/check.sh` passes.
- **P2: falsified as written.** After the change, 6 of 76 hard51 examples stay unrunnable, against a predicted maximum of 3 (`p2-replay.json`).
  - Five are Go tests saved as `.txt` with no `run:` line, and one is a markdown note.
  - None of the 76 has an `at:` line, because the directive is new, and many run lines end in a note such as "(copy this file to ...)".
  - Parsing alone therefore does not make past examples judge. The intake guidance has to change what agents write. Only P3 can show that.
- **Verify on this change: parked at tier high.** The tier counted untracked local setup files (`.claude/settings.json`, `.factory/overrides.toml`) and the ticket's examples, 720 lines in 9 files. Per the rules, the overrides file was not hidden, and the park was not self-approved.

## Owner decisions

1. Approve the parked run, or tell me to rescope it.
2. Should an example that exists but cannot run become a verify `fail` instead of a silent skip? This is a gate change. Today, verify drops an unrunnable example from its evidence altogether.
3. Approve P3: three factory-arm container trials on the protonmail Dq2jKc4 task, pinned to Claude Code 2.1.332 with `--max-weekly 0.9`. This is a tuning-set check only.
