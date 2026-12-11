# H26 results: the skill fix removes the stalls; cost prediction narrowly fails

Run 2026-12-11, 72 trials (18 per arm, all valid), vague set at L2, $9.87. Raw: `raw/{head,fix,pre,baseline}.{jsonl,md}`.
Pre-registration: HYPOTHESIS.md (bdbeeae). Fix: 2771331.

| Arm | Kernel stalls | Task passes | Cost per pass | vs baseline | Turns | Output tokens | Seconds | Questions | Denials |
|---|---|---|---|---|---|---|---|---|---|
| HEAD (7c0e969) | 7/18 | 18/18 | $0.191 | 2.7x | 13.6 | 5,785 | 45 | 8 | 5 |
| FIX (2771331) | 0/18 | 18/18 | $0.149 | 2.1x | 10.0 | 4,291 | 31 | 0 | 0 |
| PRE (36377eb^) | 0/18 | 18/18 | $0.138 | 2.0x | 9.6 | 4,111 | 31 | 0 | 0 |
| baseline | n/a | 18/18 | $0.070 | 1.0x | 7.2 | 1,985 | 16 | 0 | 0 |

Kernel stall: a run record under `.factory/runs/` not in `done` or `integrate` at the end of the trial,
or no run record. HEAD's 7 stalls were all in `build` or `parked` with a final message asking how to
change a frozen reject example. An earlier draft gave PRE 1 stall; that was a bench parser bug (see
`../asking/RESULTS-H28.md`), and the re-parsed count is 0.

## Predictions

1. **Replication, held:** HEAD stalled 7 of 18 (needed at least 6).
2. **Fix, held:** FIX stalled 0 of 18 (needed at most 3).
3. **No loss, held:** FIX passed 18 of 18.
4. **Cost, falsified:** FIX cost per pass was 22% lower than HEAD's; the prediction was at least 25%.
   FIX is 2.1x baseline, outside the 1.2x GOAL.md sets for tight specs.

The pre-registered secondary label (the H21 final-message regex) does not separate the arms: it
matches 9 FIX trials whose final messages report the example step positively ("No reject example was
written, because the change doesn't start refusing any input"). The kernel label is primary, as
registered.

## What this shows

- The reject-example stalls were caused by the skill text and are gone with the text fix. Later runs
  of the same build still stall at a lower rate (H26b 3/36, H26c 3/54, H28 4/54) for other reasons,
  most often a wrong frozen example the agent cannot amend. No kernel change is needed
  for them; `proposals/freeze-proves-examples.md` stays as a stronger guarantee, not a requirement.
- With the fix, the fast-lane example step costs about 8% over PRE (0.149 vs 0.138 per pass), so it is
  no longer the factory's cost problem.
- **The remaining cost is the factory itself:** on fully stated asks the factory spends about 2x
  baseline (more turns, 2x output tokens, 2x wall time) and passes the same tasks. That is the
  next target (H27).
- H21's asking result was measured on the stalling build. Whether the fixed build asks better is H26b.
