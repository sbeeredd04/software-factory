# Factory lab: goal and pre-registered endpoints (2026-12-05)

## Goal

Make the factory a stack that ships at least as reliably as bare Claude Code and pstack, on
both tight specs and vague asks, and prove it on tasks frozen before any tuning. A tight spec
must cost close to baseline; a vague ask must get the clarification or grounding it needs.

## Why now

On HARD-51 (SWE-bench Pro, one trial per arm, run quality3-r1) the three arms were within
noise of each other, and the same arm repeated on a second run flipped on 21 to 26 percent of
tasks. On the five-step sagas baseline passed 6/6 at the lowest cost; factory cost 2.4x
baseline. Factory lost trials to its own mechanics (a park at the approval gate in unattended
mode, a verify that hung, a done claimed without a test run), not only to model mistakes.

## Sets

- Development set: HARD-51, the 51 ids of scaleapi SWE-bench_Pro-os `v2/hard51_ids.txt`, and
  the trajectories already captured on it. All forensics and tuning use only this set.
- Held-out set: `bench/swe-pro/results/heldout/ids.txt`, the first 100 of the 591 other V2
  tasks ranked by `sha256('stackbench-heldout-v1:' + id)` (`bench/swe-pro/heldout.py`).
  Frozen and committed before any factory change. Blocks of the next 100 in `ranked.txt` are
  added only by a decision written before the run, never after seeing results.

## Primary endpoint

Per-task pass fraction on the held-out set, three trials per arm per task, graded by the
pristine-image re-grade. Arms: baseline, factory (the changed one), pstack, all on one harness
commit, one Claude Code version, `claude-sonnet-5-5` for every agent and subagent.

- Comparisons: factory vs baseline and factory vs pstack, paired by task, two-sided sign test
  on per-task pass fractions (ties dropped), alpha 0.025 each.
- Success: factory's pooled pass rate is no more than 3 points below either arm (stated as a
  one-sided 97.5 percent bound) and its cost per task is at most 1.5x baseline. A claim of
  "better" needs the sign test to reject.

## Secondary endpoints

- pass^3: tasks passed in all three trials, per arm.
- Self-inflicted failures: trials lost to the stack's own mechanics (parked, gate refused, hung
  verify, done claimed with no test run after the last edit). Target zero.
- Cost, turns and wall time per trial; overhead ratio to baseline on tight-spec tasks.
- Blinded pairwise quality judgement of the final diffs.
- Vague-ask track (designed in this lab, authored blind to the factory design): pass rate and
  the questions or assumptions each arm records.

## Validity rules (fixed now)

- A trial killed with exit 137 well under its timeout, or failed by the harness before the
  agent ran, is void and re-run once; a second void counts as a failure for every arm alike.
- The re-grade on a pristine image is primary; the in-place grade is reported beside it.
- No task, arm or trial is dropped after results are seen. Every deviation is logged in
  [NOTEBOOK.md](NOTEBOOK.md) with its date.

## Hypotheses

- H1 ceremony tax: factory spends turns on bookkeeping that tight specs do not need.
- H2 self-inflicted stops: gates and parks built for an attended developer end unattended runs.
- H3 verification quality: factory's done is not tied to evidence (a test run after the last
  edit, a reproduced failure that now passes).
- H4 codebase as prompt: factory leaves nothing in the repo that makes the next mistake harder.
- H5 vague asks: on an underspecified ask, factory neither grounds nor asks better than baseline.
