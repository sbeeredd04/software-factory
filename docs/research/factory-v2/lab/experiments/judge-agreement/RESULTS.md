# H17 results: does the factory's judge agree with the real grade? (2026-12-11)

33 saved HARD-51 trials (29 right patches, 4 wrong by the pristine re-grade), replayed in the
task containers with no network. Full per-trial tables: `python3 -B analyze.py` (output below
the verdicts is regenerated from raw/).

## Deviation from the pre-registration

The first pass could not pull 17 images: the task images are published for linux/amd64 only and
this host is arm64. run.sh now falls back to `--platform linux/amd64` (emulated); the 17 were
rerun. No trial was dropped. Emulation may add build failures; the env:build cases below include
trials that also failed natively (flipt c172805), so not all are emulation.

## Verdicts

| Prediction | Result | Verdict |
|---|---|---|
| P1: agent tests pass on at least 80% of right patches | 19 of 29 (66%); 3 fail, 7 do not build | falsified (env counts as failure, as pre-registered) |
| P2: agent tests pass on at least 3 of the 4 wrong patches | 2 pass, 1 fails, 1 does not build | inconclusive |
| P3: old tests on the agent's source flag a wrong patch, at most 10% of right ones | 0 flags; 3 of 4 wrong and 6 of 20 right fail to compile instead | inconclusive |

## Findings

1. **The base side of verify mostly measures compilation, not behaviour.** In the fair-base run
   (agent source reverted, agent tests kept), 27 of 33 trials fail to build, 5 fail at run time
   and 1 (a wrong patch) passes. A base "fail" verdict therefore says "the new API does not exist yet", for right and
   wrong patches alike. This weakens the fair-base proposal as written: a fair base must separate
   build failure from behavioural failure, or the discrimination check stays meaningless.
2. **The agent's own tests are a weak judge of right patches.** A third of right patches fail or
   do not build under the agent's own test command, so a verify built on them raises false alarms
   about one time in three on this corpus.
3. **They are also blind to some wrong patches.** 2 of the 4 wrong patches pass their own tests.
   Small sample; consistent with H15.
4. **Old tests that stop compiling are a signal, but a noisy one.** Counting "original tests no
   longer compile on the agent's source" as a flag catches 3 of 4 wrong patches but also 6 of 20
   right ones (30%), above the 10% limit (exploratory, not pre-registered).

## What follows

- The judge needs a build-versus-behaviour split before any verdict is trusted (both sides).
- The field data (experiments/pr-mining) shows the agent's verdict was the only gate for a month
  of merges, so these false alarm and miss rates are shipping decisions, not lab numbers.
- Next test: H20 feature-map oracle, which uses old behaviour of untouched features and does not
  depend on the agent's tests compiling against old code.
