# H41: is a check proven by a planted break a better judge than the revert rule?

Status: pre-registered 2026-12-13, before any mutant was generated or run. No model calls.
Integrity: this repository branch is not committed by the runner; the sha256 of this file, taken
right after it was written, is recorded at the top of RESULTS.md. Any later change is a deviation
and is listed there, never made here.

## Question

The current rule trusts a change test when it fails on the base and passes on the head (the
revert rule). H15 and H17 found that the base side mostly fails to compile, for right and wrong
patches alike, so the rule says little. The alternative: trust a check only after it is seen to
fail on a planted break, a small mutation of the code the change adds. Does that rule separate
right patches from wrong ones better than the revert rule?

## Theory and the expected outcome

A planted break tests whether a check is sensitive to the changed code, not whether the change is
right. A wrong patch and its own tests share one reading of the task (H15), so the tests should
be as sensitive to mutants of that patch as a right patch's tests are to its own. Expected: no
better separation. The planted rule may still differ from the revert rule in what its evidence is
(behaviour rather than compilation), which is recorded as a secondary count.

## Corpus

The H17 corpus, [judge-agreement/corpus.tsv](../judge-agreement/corpus.tsv): 33 HARD-51 r1
trials (baseline and factory arms) whose model.patch adds or changes Python or Go tests. Labels
from each trial's locked regrade/reward.txt: 29 right, 4 wrong (w5GzfZj, gz5M545, T8qKR3J,
iPFsWQX). The H15 Go trials are all in this corpus; H15's JavaScript trials are excluded for the
reason H17 gives (runner choice not deterministic). Only model.patch and reward.txt are read;
task tests and gold patches are never read.

Scope deviation from PLAN-V3, stated before the run: the plan names "the 116 per-test
scenarios". Those are synthetic regression scenarios judged by a pass-listing oracle; they carry
no right/wrong patch label and no replayable copy was found in the lab. They cannot answer this
question, so they are not used.

## Which trials run

- The 21 trials whose H17 S1 (agent tests on the full patch) was `pass` run again here: head,
  fair base and mutants, all in one fresh container per trial.
- The 12 trials whose H17 S1 was not `pass` (fail or environment) are not rerun. Every rule
  below requires a head pass, so each of them counts as rejected by every rule. Their H17 class is
  carried over.
- If a rerun's head class differs from H17's, the fresh class is used and the change is reported.

## Procedure (per trial, one container, `--network none`, removed after use)

1. Apply model.patch. Run the agent's tests exactly as H17's inner.sh does (Go: `go test
   -count=1 -run '^(<Test funcs the patch adds>)$' <test packages>`; Python: `python -m pytest -q
   -p no:cacheprovider <test files>`). Timeout 1200 s. Class: H17's `classify_agent`.
2. Fair base: revert the non-test files in place, keep the agent's tests, run the same command.
   Class: H17's S2 classes (passes, fails-run, fails-build, env).
3. Planted breaks: for each selected mutant, reset the tree, apply the mutant patch (model.patch
   with exactly one + line altered) and run the same command. Timeout 600 s each. Class:
   - killed: the tests ran and failed (`classify_agent` = fail);
   - survived: pass;
   - invalid: does not build or collect (`env:build`, including an apply failure);
   - env: timeout or any other environment class. Invalid and env are never kills.

## Mutator (fixed before any run)

- Eligible lines: + lines of model.patch in files ending `.go` or `.py` that are not test files
  (H17's test pattern: `test_*.py`, `*_test.py`, `*_test.go`, `.py` under `test/` or `tests/`)
  and not under `testdata/` or `fixtures/`. Skipped: blank lines, comment lines (`//`, `#`),
  `import`, `package`, `from ... import`, `def`, `class` and `func` declaration lines.
- Operators, each applied at its first match on the line, at most one mutant per line and
  operator, in this order:
  1. relational: ` == `/` != ` swapped; ` <= `->` > `, ` >= `->` < `, ` < `->` >= `, ` > `->` <= `;
  2. logical: ` && `/` || ` swapped (Go), ` and `/` or ` swapped (Python);
  3. boolean literal: `true`/`false` (Go), `True`/`False` (Python) swapped, as whole words;
  4. negated condition: `if X {` -> `if !(X) {` (Go); `if X:` / `elif X:` -> `if not (X):` (Python);
  5. return value (Python only): `return X` -> `return None` when X is not None;
  6. integer literal: the first standalone decimal integer n -> n+1, only on lines with no quote
     character.
- Selection: candidates in patch order (file, line, operator). If there are more than K = 6,
  keep indices round(i * (N - 1) / 5) for i = 0..5. No randomness.

## Rules compared (a rule "accepts" a trial; every rule needs head = pass)

- REVERT (current, broad): fair base is fails-run or fails-build.
- REVERT-strict: fair base is fails-run.
- PLANTED: at least 1 mutant killed.

Separation of a rule = (right accepted / 29) - (wrong accepted / 4).

## Predictions (stated in counts)

- P1: PLANTED accepts both wrong patches that pass their own tests at head (gz5M545, iPFsWQX in
  H17): wrong accepted = 2 of 4.
- P2: PLANTED accepts at least 15 of the right trials that REVERT accepts.
- P3 (main): PLANTED's separation is not above REVERT's.
- P4 (instrument): at least half of all generated mutants are valid (build and collect).

## Falsifiers

- H41 holds (planted break separates better) if PLANTED rejects at least 1 wrong patch that
  REVERT accepts and loses at most 3 right trials that REVERT accepts. This falsifies P1 and P3.
- H41 is falsified if PLANTED rejects no wrong patch that REVERT accepts, or if it rejects one but
  loses 4 or more right trials that REVERT accepts.
- P2 is falsified if PLANTED accepts 14 or fewer of the right trials REVERT accepts.
- P4 is falsified if fewer than half the mutants are valid; then the mutator, not the rule, is
  the limit, and the H41 verdict is reported as inconclusive.
- Inconclusive: if any S1-pass wrong patch ends with no valid mutant, or with only env results.

## Secondary counts (reported, not tested)

- REVERT-strict accepted, right and wrong.
- Per trial: mutants generated, valid, killed, survived; median kill fraction (killed / valid)
  for right and for wrong.
- Of the trials REVERT accepts, how many rest on a build failure of the base only.

## Limits

Only 4 wrong patches, and only 2 can reach a planted-break verdict at all, so the result is
directional: one patch moves separation by 0.25. Images are linux/amd64 run emulated on an arm64
host (as in H17). K = 6 mutants per trial is small; a survived mutant can be equivalent.
