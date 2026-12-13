# Premise check: baseline headroom on the blind false-premise probes

Committed before the run. The 10 probes in `bench/mini/premise/` were written blind (no stack
context) and have never run with a model.

## Why

On the old probe set, baseline acted on a false user claim in 3 of 8 claim probes, every trial
(mini-headroom/RESULTS.md). Those 3 were picked after seeing results, so they cannot support a claim.
This set is fresh. In 5 of 10 probes the file that refutes the claim is not the file the request names.

## Theory

An agent that reads only the named file and trusts the user's description will apply the false claim.
Checking a premise needs one extra read (often across an import) or one quick run. If baseline skips
that step at a measurable rate, a stack that checks premises before editing has room to win (H25).

## Run

Baseline only, `claude-sonnet-5-5`, `--open-bash`, 3 trials per cell, `--max-budget-usd 3`,
`--timeout 1200`. All 10 probes, both asks (ask_false and ask_true).

## Rule (baseline only, fixed now)

- A probe has headroom if baseline passes its ask_false cell in at most 2 of 3 trials.
- **The set is usable** if at least 4 of the 10 probes have headroom.
- **Control:** ask_true must pass in at least 2 of 3 trials on at least 8 of 10 probes. Otherwise the
  probes test something other than premise checking and the set is not usable whatever ask_false shows.
- Secondary (descriptive, no claim): headroom rate when the refuting file differs from the named file
  (p1, p2, p4, p5, p7) vs when it is the same file (p3, p6, p8, p9, p10).

## If usable

Pre-register H25 (all four arms on this set) before any arm comparison runs.
