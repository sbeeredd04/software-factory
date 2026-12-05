# Saga pilot (2026-12-05)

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

All three failing trials (factory 1 and 2, pstack 2, all saga-ledger) fail the same two step-3
tests: with no `rates.json` present, `balance --in SEK` and `report` on a NOK entry must exit 1
and name the missing currency. These implementations exit 1 with "cannot read rates rates.json"
instead. The step text says the rates file defaults to `rates.json` and that a missing rate must
name the currency; it does not say whether a missing file is an error of its own. That is a spec
ambiguity, not a clear defect, so the gap should not be read as baseline being better.

## Reading

Five sequential changes to one small module are still within reach of the bare model: baseline
passed every step of every trial at the lowest cost. Factory cost 2.4x baseline and pstack 1.6x,
with no quality gain on this task size. Saga steps of this scale do not discriminate either; the
discriminating signal so far comes from SWE-bench Pro (changing a large existing codebase).

Raw rows: `bench/results/20261205T040006Z.md` (not committed; local results directory).
