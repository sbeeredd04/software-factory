# H41 results: planted-break rule vs revert rule

Pre-registration: [HYPOTHESIS.md](HYPOTHESIS.md), sha256
`7901b31d7cda673dd0162dc059eb5db40c0d8ca0ca5bf6dfe9e349ca47cbf535`, written 2026-12-13T06:41:21Z,
unchanged after the run (same sha256). Run 2026-12-13 06:42-07:06 UTC. Scripts: mutate.py,
run.sh, inner.sh, analyze.py; tests: tests/test_planted_break.py (12 pass). Raw output: raw/.
Mutant definitions (id, file, operator, line before and after): mutants/<trial>.tsv, regenerated
with the same deterministic mutate.py after the run.
Table regenerated with `python3 -B analyze.py`. No model calls.

## Deviations

None in procedure. All 21 rerun trials gave the same head class (pass) and the same fair-base
class as H17. The mutant patches used in the run were written to a scratch directory and deleted;
the per-trial tables in mutants/ were regenerated afterwards and match the run's listings.

## Counts

Corpus 33 trials: 29 right, 4 wrong. 21 rerun (head pass in H17), 12 carried over as rejected by
every rule. 125 mutants generated on the 21 reruns: 121 valid (killed or survived), 3 invalid
(did not build or collect), 1 env (pytest internal error, exit 3).

| rule | right accepted | wrong accepted | separation |
|---|---|---|---|
| REVERT (current) | 19/29 | 2/4 | 0.155 |
| REVERT-strict | 3/29 | 0/4 | 0.103 |
| PLANTED | 17/29 | 1/4 | 0.336 |

Head-pass trials, mutants killed / valid:

| trial | label | task | killed/valid | REVERT | PLANTED |
|---|---|---|---|---|---|
| gz5M545 | wrong | flipt cd18e54 | 2/6 | yes | yes |
| VKWjnuh | right | flipt cd18e54 | 0/6 | yes | no |
| iPFsWQX | wrong | vuls e1fab805 | 0/6 | yes | no |
| Ssbd6Bq | right | vuls e1fab805 | 0/5 | yes | no |
| the other 17 right | right | 12 tasks | 1 to 6 killed each | yes | yes |

## Against the predictions

| item | threshold | count | verdict |
|---|---|---|---|
| H41 | PLANTED rejects >= 1 wrong that REVERT accepts, loses <= 3 right | rejects 1 (iPFsWQX), loses 2 (VKWjnuh, Ssbd6Bq) | holds |
| P1 | PLANTED accepts both head-pass wrong patches | accepts 1 of 2 | falsified |
| P2 | PLANTED accepts >= 15 of the 19 right REVERT accepts | 17 | holds |
| P3 | PLANTED separation <= REVERT separation | 0.336 vs 0.155 | falsified |
| P4 | >= half the mutants valid | 121/125 | holds |

## Secondary counts

- REVERT accepts that rest on a base build failure only: 18 of 21.
- Median kill fraction (killed/valid) on head-pass trials: right 0.33 (19 trials), wrong 0.17
  (2 trials).
- The two tasks that have both a right and a wrong head-pass trial: PLANTED accepts the right
  trial in 0 of 2 and the wrong trial in 1 of 2. In vuls e1fab805 both the right and the wrong
  trial have 0 kills; the wrong patch rejected there is rejected together with the right one.
- Not pre-registered: mutants in a directory other than the Go test files' directories (the
  agent tests are run with -run on those packages only): iPFsWQX 6 of 6, Ssbd6Bq 6 of 6,
  VKWjnuh 0 of 6, gz5M545 1 of 6. Not computed for Python, whose tests always sit in other
  directories.
- Head-pass wrong patches the rule can reach: 2 of 4 (w5GzfZj and T8qKR3J fail or do not build
  at head and are rejected by every rule).

## Limits

- The pre-registered verdict rests on one wrong patch; one patch moves separation by 0.25.
- Single-line string detection does not see Python triple-quoted text: at least one mutant
  (SA9XvRJ m01) altered prose inside a docstring and can only survive.
- K = 6 mutants per trial; survivors may be equivalent mutants. linux/amd64 images ran emulated
  on an arm64 host.
