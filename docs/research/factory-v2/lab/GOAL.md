# Factory lab: goal and pre-registered endpoints (2026-12-05)

## Goal

Make the factory a stack that ships at least as reliably as bare Claude Code and pstack, on
both tight specs and vague asks, and prove it on tasks frozen before any tuning. A tight spec
must cost close to baseline; a vague ask must get the clarification or grounding it needs.

## Why now

On HARD-51 (SWE-bench Pro, one trial per arm, run quality3-r1) the three arms were within
noise of each other, and the same arm repeated on a second run flipped on 21 to 26 percent of
tasks. On the five-step sagas baseline passed 6/6 at the lowest cost; factory cost 2.4x
baseline. Forensics on HARD-51 (see [NOTEBOOK.md](NOTEBOOK.md)) show factory's mechanics cost
turns and report the wrong status (16 of 17 parked trials had a correct patch); they cost
almost no trials on the pristine re-grade. The case for change is cost and honest status, and
the ceiling the bare model already reaches.

## Sets

- Development set: HARD-51, the 51 ids of scaleapi SWE-bench_Pro-os `v2/hard51_ids.txt`, and
  the trajectories already captured on it. All forensics and tuning use only this set.
- Held-out set: `bench/swe-pro/results/heldout/ids.txt`, the first 200 of the 581 V2 tasks no
  earlier run touched, ranked by `sha256('stackbench-heldout-v1:' + id)`
  (`bench/swe-pro/heldout.py`). Frozen and committed before any factory change. More ids from
  `ranked.txt` are added only by a decision written before the run, never after seeing results.

## Primary endpoint

Per-task pass fraction on the held-out set, three trials per arm per task, graded by the
pristine-image re-grade. Arms: baseline, factory (the changed one), pstack, all on one harness
commit, one Claude Code version, `claude-sonnet-5-5` for every agent and subagent.

- Paired difference: for each task, factory's pass fraction minus the other arm's. Its mean
  over tasks gets a 95 percent two-sided interval from a task-level bootstrap (10,000 resamples,
  seed 0). Comparisons: factory vs baseline and factory vs pstack.
- Success: the interval's lower bound is above -5 points for both comparisons, and factory's
  mean cost per trial (total cost / trials) is at most 1.5x baseline's. A claim of "better"
  needs a two-sided sign test on per-task pass fractions (ties dropped) to reject at 0.025.

## Secondary endpoints

- pass^3: tasks passed in all three trials, per arm.
- Self-inflicted failures: trials lost to the stack's own mechanics (parked, gate refused, hung
  verify, done claimed with no test run after the last edit). Target zero.
- Cost, turns and wall time per trial; overhead ratio to baseline on tight-spec tasks.
- Blinded pairwise quality judgement of the final diffs.
- Vague-ask track (designed in this lab, authored blind to the factory design): pass rate and
  the questions or assumptions each arm records.

## Amendment 1 (2026-12-05, before any held-out trial)

Power was recomputed from the two HARD-51 runs (47 tasks with two trials each for baseline and
factory): within-task variance 0.128 and 0.106, between-task variance of the true difference
0.013. At 100 tasks and three trials the standard error of the mean difference is 3.0 points,
which gives 17 percent power for a 3-point non-inferiority margin when the arms are equal. The
held-out set grows to 200 tasks (SE 2.1 points) and the margin to 5 points: 65 percent power at
true equality, 99 percent to detect a 10-point gain, 54 percent for 5 points. Two pilot ids
were in the first 100; every id an earlier run touched is now excluded. The cost criterion
became the mean per trial, not the median. On HARD-51 the mean cost ratio was 1.65, so cost is
the binding criterion today. 1,800 trials is about 59 points of weekly quota, so the held-out
run waits for the quota reset and may span two weeks; both halves run the same harness commit.

## Amendment 2 (2026-12-05, before any held-out trial)

- The adversarial critic found that the harness's Bash timeout and background settings did not
  take effect in quality3-r1 ("moved to the background" after 120 s in 18, 30 and 23 trials of
  51). No held-out trial runs until a container smoke run shows them in effect, for every arm
  alike. Cost, turn and verify-time comparisons from quality3-r1 are provisional.
- The pstack arm is reported as "Sonnet plus the poteto-mode preamble": its playbooks, subagents
  and principle leaves never ran in quality3-r1.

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

## North-star goal (owner, 2026-12-10)

Finish the factory and its research paper so that the factory is the stack a Claude Code user
should run by default, and every reason for that is backed by theory, a pre-registered
experiment and measured evidence. "Default" is earned by evidence, not asserted: the paper must
show where the factory wins, where it ties, and where it loses.

### Completion condition

All of these hold, each from a run frozen before tuning:

1. **Mini bench (Tier 1):** on the blind vague-ask set and the behaviour probes, factory is
   better than baseline, pstack and a Matt Pocock skills arm on the primary metric of
   amendment A3 (cost per solved task, self-inflicted failures), with pass fraction no worse than
   5 points below any arm, and on tight-spec tasks costs at most 1.2x baseline.
2. **Held-out SWE-bench Pro (Tier 2):** the primary endpoint above succeeds against baseline
   and pstack.
3. **Outside benchmark:** the same non-inferiority result on one benchmark not used in design
   (SWE-Milestone or FeatBench), to rule out tuning to SWE-bench Pro.
4. **Honest judge:** on H17-style replays, the factory's verify verdict agrees with the
   pristine re-grade at least as often as any other arm's self-report.
5. **Trusted throughput (H19):** on blind product-build specs, factory ships more
   correct, regression-free, claimed-done features per dollar than every other arm, with done
   claims at least 90 percent precise. This is the case for scale: volume is bounded by how much
   agent work can be trusted unreviewed and run at once, not by verification alone.
6. **Paper:** every claim in `paper/` links to a hypothesis file, its raw outputs and a
   reproducible command; an adversarial reviewer pass finds no unsupported claim.

If an arm beats the factory on any item, the paper says so, and the factory either adopts what
made it win or the claim of being the default is narrowed to where the evidence holds.

### Prior that constrains the plan

Published harness comparisons (HarnessTax, Freehand; second-hand summaries, see FAST-LOOP.md)
find that a harness barely moves pass rate on frontier models but changes cost a lot. So the
realistic win is equal pass rate at lower cost, fewer self-inflicted failures, an honest done
claim, and better handling of vague asks. Raw pass rate is a guard, not the expected win.
