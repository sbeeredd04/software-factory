# Saga results (2026-12-05)

Two five-step sagas (saga-ledger, saga-inventory) x three arms x three trials, claude-sonnet-5-5
for every arm and subagent, `--open-bash`. Each step is a fresh `claude -p` session in the same
container; after step K the hidden tests of steps 1..K run with only python3 on PATH, then are
removed. Both sagas were fixed before the run and every trial counts.

| arm | full passes | hidden tests (final, cumulative) | total cost USD | mean turns per trial |
|---|---|---|---|---|
| baseline | 6/6 | 615/615 | 2.36 | 18 |
| factory | 4/6 | 611/615 | 5.63 | 63 |
| pstack | 5/6 | 613/615 | 3.68 | 26 |

No trial was capped or escalated; all 18 are valid.

## The only misses

All three failing trials (factory 1 and 2, pstack 2, all saga-ledger; each diff replayed against the
step-3 tests) fail the same two step-3 tests: with no `rates.json` present, `balance --in SEK` and
`report` on a NOK entry must exit 1 and name the missing currency. These implementations exit 1
with "cannot read rates rates.json" instead. One reading of step 3: with no file there is no rate
for SEK, so the error must name SEK (baseline read it this way in 3/3 ledger trials, as did the
reference). The other: a missing rates file is its own error. The text does not settle it
explicitly. At n=6 per arm, 6/6 against 4/6 is no evidence of a difference in either direction.

The arm entry command is prefixed to every step's prompt, not only step 1; factory's turns are
spread evenly across steps (about 12 each).

## Reading

Five sequential changes to one small module are still within reach of the bare model: baseline
passed every step of every trial at the lowest cost. Factory cost 2.4x baseline and pstack 1.6x,
with no quality gain on this task size. Saga steps of this scale do not discriminate either; the
discriminating signal so far comes from SWE-bench Pro (changing a large existing codebase).

Per-trial rows: [SAGA-RESULTS-rows.md](SAGA-RESULTS-rows.md).
