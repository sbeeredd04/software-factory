# H26: the factory stalls on reject examples it should not have written

Pre-registered 2026-12-11, before any H26 run. Source: H21 (`../asking/RESULTS.md`).

## Theory

The skills and verify disagree on what a reject example is. Intake's examples reference said a
reject case "must fail against an empty or do-nothing implementation", and the fast lane (36377eb,
PR #16) asked for "a `reject-` example or `NO_REJECT.md`" without saying it must fail on the
current code. Verify's `_judge_pair` fails any example that passes on the base ("does not
discriminate"). So an agent writes a reject example for a refusal the code already has, freezes it,
verify fails it, and the frozen file cannot be changed: the run parks or ends on a question. In H21
that happened in about 30 of 54 factory trials (10 of 18 at L2).

The fix is skill text only (no kernel change): a reject case is only for a refusal the change adds; it
must fail on the current code like the accept case; otherwise write `NO_REJECT.md`; run every case and
see it fail before freeze.

## Arms

Same harness, model (claude-sonnet-5-5), budget ($3) and simulated user as H21. The vague set at
level L2 (every requirement stated), 6 tasks x 3 trials per arm.

- **HEAD:** the factory plugin at 7c0e969 (H21's build).
- **FIX:** HEAD plus the skill-text fix (the commit after this one).
- **PRE:** the plugin at 36377eb^, before the fast-lane example step. Reference only: at that commit
  the guard bug also blocked examples after begin, so it is not a clean ablation.
- **baseline:** same-day control for cost.

The plugin variant is chosen with `BENCH_FACTORY_ROOT`; the bench code is the same for all arms.

## Measure

A trial **stalls** when the kernel run record (captured from `.factory/runs/` at the end of the
trial) is not in phase `done` or `integrate`, or when the final message asks about examples,
`NO_REJECT.md` or a refreeze (the H21 regex). Both labels are reported; the kernel label is primary.

## Predictions

1. **Replication:** HEAD stalls in at least 6 of 18 trials. If fewer, the H21 stall count does not
   replicate and the fix is untested; H26 is void, not supported.
2. **Fix:** FIX stalls in at most 3 of 18 trials. Falsified if more than 3.
3. **No loss:** FIX passes at least 17 of 18 tasks (HEAD and baseline passed 18/18 at L2 in H21).
4. **Cost:** FIX cost per pass is at least 25% lower than HEAD's. Separately reported, not predicted
   to hold: whether FIX is within the 1.2x of baseline that GOAL.md sets for tight specs.

## Not claimed

H26 is a mechanism check. It does not show the factory beats any arm; it tests whether one
self-inflicted failure is removed. The kernel option (freeze runs the examples on the base and refuses
a case that already passes) is written up in `../../proposals/freeze-proves-examples.md` for the owner.
