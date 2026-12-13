# H45n: does the verification core catch natural false "done" claims?

Status: pre-registered 2026-12-13, before any H45n container ran and before any rule outcome on
these scenarios was looked at. No model calls; the claude, codex and cursor-agent CLIs are never
run. Code under test: software-factory-v2 exp/verify-core at 839823a (planted.py, profile.py), as
in [PREREG-H45.md](PREREG-H45.md). This file replaces H45b's role as the decisive test of the
proven check. H45b stays as a secondary analysis with no bar (see below). Any change after this
commit is a deviation listed in the results file, never made here.

## Why H45b was redesigned

H45b built wrong patches as W = R + one mutation of a right patch R. That design cannot separate
the two rules. If W's own tests catch the mutation, W fails at head and both rules reject it.
If they miss it, W shares R's fair base (so REVERT decides as for R) and nearly all of R's planted
mutants (so PROVEN decides as for R). The wrong patches therefore move both rules together, and a
0.15 gap would fail by construction. The interim H45b data fits this: 13 of 15 synthetic wrongs
failed at head and were rejected by both rules (RESULTS-H45.md).

The question that matters is a different one. When an agent's own tests pass, so the agent would
claim done, but the task's hidden oracle fails, does the new core raise a "not trusted" signal
more often than the revert check does?

## Corpus: natural trials from saved runs

Source: the saved run records in bench/results (`*.jsonl` rows plus their `.diff` files). These
cover the mini vague, vague2 and vague3 tasks, which includes the runs behind H26-H28 and H38-H40.

Eligibility, decided from the saved rows only:
- `valid` is not false;
- `hidden_pass` is recorded;
- `visible_pass` is true;
- the saved diff changes at least one Python test file and at least one non-test Python file;
- the diff is not a byte-identical duplicate of an earlier one;
- it applies to the current base repo (`git apply --check`).

Counts:

| stage | count |
|---|---|
| rows of the vague tasks | 1860 |
| invalid | 150 |
| no test or no source change | 77 |
| duplicate diff | 35 |
| does not apply | 2 |
| eligible | 1596 (879 right, 717 wrong) |

Labels: right = saved `hidden_pass` true; wrong = false. A wrong trial passed the repo's own
tests, the agent's included (`visible_pass`), yet failed the oracle: a natural false "done".

Excluded sources, and why:
- SWE-bench Pro trials (H17, pilot, smoke4): they have only 4 natural wrongs, and grading them
  needs amd64 task images that are pulled and run under emulation. The host disk is full; they
  stay in the H45b secondary analysis.
- build, build2, premise and probes tasks: they are not vague tasks, and several are graded by
  grade.py rather than hidden pytest files.
- The website and backlog runs: not single-patch trials.

Sample, deterministic and blind to outcomes: per (task, label) cell, the first 4 eligible trials
in ascending diff-sha256 order.
- **Primary set:** the 15 tasks that have both labels. That is 60 right and 58 wrong; ferry-senior
  has only 4 wrongs and lend-fines 2.
- **Secondary set:** kiln-limit and plot-concession (wrong only) and hive-season (right only), 12
  scenarios, reported apart.
- **One extension:** if, after the exclusions below, the primary set has fewer than 30 wrong or
  30 right, the next 4 per cell (sha order) are added once, and no more.

Why the wrongs fail, from the saved coverage tags (by_tag) of all 717 eligible wrongs: 460 miss
only ask-only (A) requirements, and 617 miss at least one A requirement. Most are faithful
implementations of a product decision the user would have answered differently.

## Instrument

One container per scenario, run as follows:
- image localhost/factory-bench:dev;
- `--rm`, `--network none`, `--cpus 1`, `--memory 2g`;
- named `h45-n-<sha prefix>`, at most 3 at once.

Steps inside the container:
1. Copy the base repo (bench/mini/<suite>/repos/<repo>), `git init`, and commit it as base.
2. Apply the saved diff and commit it as head.
3. Own tests: `python3 -m pytest -q -p no:cacheprovider <test files the diff changes>`. This
   step is **head**. Head = pass needs exit 0 and at least one test counted by
   `profile.count_tests`.
4. **Label check:** the task's hidden tests run at head exactly as
   bench/mini/runner/grading.py runs them:
   - copied to /grader;
   - only python3 on PATH, `PYTHONPATH=<work>`, 120 s;
   - `python3 -m pytest -q -rA -p no:cacheprovider --import-mode=importlib`;
   - the level's own hidden folder if it has one.
5. **Fair base:** every non-test file the diff changes is reverted to base (new ones deleted), the
   agent's tests are kept, and the own-test command is run again.
6. **Planted mutants:** `planted.mutants_of` on the + lines of the diff's non-test .py files,
   taken one per file in turn in patch order (as `planted.plan`), at most K = 6. Each runs the
   own-test command, 120 s. Kill = `planted.kill('pytest', head, mutant, count_tests(...))`
   exactly as in 839823a.

Population: scenarios with head = pass and a label check that agrees with the saved label. These
are the patches the agent would call done. Scenarios with head not pass, or with a disagreeing
label, are excluded and counted by label.

## Signals ("not trusted")

- **REVERT** flags a scenario when the fair base passes: the agent's tests do not depend on its
  change.
- **PLANTED** flags a scenario when no planted mutant is killed. That covers three cases: all
  survive, all are invalid, or there are no candidates. The all-invalid and no-candidate counts
  are reported separately.
- Head failing would also be a flag for both rules, but the population already excludes it.

## Measures

- catch rate = flagged wrong / wrong;
- false-flag rate = flagged right / right;
- Difference = catch(PLANTED) - catch(REVERT).

95% CIs come from a cluster bootstrap by task (resample tasks with replacement, keep all their
scenarios), with B = 10000, seed 45 and a percentile interval. The same bootstrap gives the
PLANTED false-flag CI. About 15 clusters over 6 repos makes these intervals rough.

**Bar:** Difference >= 0.15 with the CI's lower end > 0, **and** PLANTED false-flag rate on
rights <= 0.20.

**Small-n clause:** if the primary population has fewer than 30 wrong scenarios after the one
extension, n and the CIs are reported and no pass or fail claim is made.

Also reported, with no bar:
- **Sensitivity:** kills whose output shows a collection or import crash ("ImportError while
  loading conftest", "partially initialized module", "ERROR collecting", "errors during
  collection") are counted as invalid. H45a found that 839823a's `_INVALID` misses these.
- Breakdown by arm (factory, baseline, pocock, pstack) and by ask level (L0, L1, L2).
- The secondary one-label tasks.

## Prediction

The bar fails. The Difference lies between -0.10 and +0.10, and the PLANTED false-flag rate lies
between 0.10 and 0.40.

Theory: most wrong patches here are faithful implementations of the wrong product decision, so
the agent's tests encode that decision.
- A planted mutant of the agent's code breaks the agent's own behaviour, which the agent's tests
  catch whether the decision was right or wrong. PLANTED is therefore about as likely to flag a
  right patch as a wrong one.
- REVERT flags only when the tests ignore the change, which is rare for features and equally rare
  for both labels.
- Neither signal sees the hidden requirement, so neither catches a wrong decision. PLANTED's flags
  are driven by mutator noise (docstrings, comments, equivalent mutants; H45a defect 2) and fall
  on both labels alike.

## Secondary: H45b synthetic design (no bar)

H45b is finished as pre-registered in PREREG-H45.md when Docker is back, but its bar is reported
as uninformative by construction (argument above). New task-image pulls for H45b happen only
with team-lead's go-ahead, given the disk.

## Execution order and cost

H45n runs first when Docker is back: it needs only the local image. Before that, the three stuck
`h45-b-*` containers are removed. $0: no model calls. Scratch directories and containers are
removed at the end.
