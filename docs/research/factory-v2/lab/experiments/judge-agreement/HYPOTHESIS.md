# H17: does a judge built on the agent's own tests tell right patches from wrong ones?

Status: pre-registered 2026-12-10, before any run. Tier 0 of [FAST-LOOP.md](../../FAST-LOOP.md). No model calls.

## Theory

In quality3-r1, the factory's verify returned `test:fail` on 15 correct patches out of 21 `test:fail` verdicts. H13 blames the base environment and the crude whole-suite command. A judge aimed at the agent's own new tests, run on the patched tree, should remove most of those false alarms.

H15 suggests the harder problem: agent-written tests agree with the agent's wrong fix. If so, no judge built on the agent's own tests can drive a useful retry, and the factory needs an independent signal. The one tested here is existing repo tests that pass on the base and fail with the agent's source change.

## Corpus

- hard51-r1 trials (baseline and factory arms) whose `model.patch` adds or changes Python or Go test files: 33 trials over 21 tasks.
- Labels come from the locked `regrade/reward.txt`: 29 right and 4 wrong, all 4 wrong ones Go.
- JavaScript and TypeScript tests are excluded, because the runner choice is not deterministic.
- Only `model.patch` and `reward.txt` are read. Hidden tests are never read. HARD-51 is the dev set.
- The trial list is [corpus.tsv](corpus.tsv).

## Procedure

One container per trial, with `--network none`, using [inner.sh](inner.sh) and [run.sh](run.sh).

- **S1:** the agent's tests on the full patch. For Go, `-run` targets the `Test*` functions the patch adds.
- **S2:** the agent's tests on a fair base: source reverted in place, agent tests kept.
- **S3, Go only:** `go test -v` on the packages of changed source files, in two states:
  - pure base;
  - the agent's source with the original tests.
  S3 counts tests that pass on the base and fail on the agent's source.

## Predictions

- **P1 (false alarms drop):** among right patches, S1 passes in at least 80%. Reference: 15 of 17 right patches with a verify test verdict got `test:fail` in quality3-r1.
- **P2 (agent tests cannot see wrong fixes):** among the 4 wrong patches, S1 passes in at least 3.
- **P3 (independent signal):** S3 flags at least 1 of the 4 wrong patches, and at most 10% of the right Go patches.

## Falsified if

- **P1** is falsified if S1 passes on fewer than 80% of right patches, counting environment failures as failures.
- **P2** is falsified if S1 fails on 2 or more wrong patches. That would mean agent tests can catch wrong fixes after all.
- **P3** is falsified if S3 flags none of the wrong patches, or flags more than 10% of the right Go patches.

With only 4 wrong patches, P2 and P3 are directional only. The H15 wrong patches can be added in a later, separately registered round.
