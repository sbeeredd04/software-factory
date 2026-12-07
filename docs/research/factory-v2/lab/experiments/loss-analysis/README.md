# Why the factory arm lost or won discordant SWE-bench Pro trials

Status: measured (trajectories, patches and regrade output), with each loss checked by a refuter agent.
Runs: quality3-r1 (8 losses, 9 wins) and hard51-r1 (5 losses, 4 wins). Both runs had the harness env bug that b97d7f9 fixed.
Raw per-trial records: `trials.jsonl` (reader output plus refuter verdict, local paths redacted).
Method: one reader agent per trial with a fixed class list; each loss got an independent refuter. 0 of 13 loss classes were refuted.

## Loss classes (13)

| Class | n | Trials |
|---|---|---|
| wrong_solution_no_check_signal | 6 | flipt-c188284, flipt-cd18e54 x2, vuls, protonmail h48StEN, protonmail 7qExCXj |
| killed_cap_timeout_or_lease | 3 | element izJWow5, flipt-3d5a345 x2 |
| verify_passed_but_wrong | 2 | ansible-de5858 WCNarye, protonmail Dq2jKc4 |
| infra_or_harness | 1 | element mpeGVXA (grader jest OOM, same patch as pstack) |
| other (factory hurt) | 1 | qutebrowser ENyUkAz |

Factory effect on losses: hurt 2, neutral 10, not used 1. Ceremony crowded out solving in 0 of 13.

## Mechanisms that repeat

1. **The checks tested the agent's reading of the spec, not the spec (5 losses).**
   - flipt-cd18e54 (both runs): the agent made `Git.Authentication` a pointer, which the spec did not ask for, then rewrote the existing tests to match.
   - ansible WCNarye: the frozen examples monkeypatched the same module attribute the code read, so verify passed on a wrong reading of "configured at init time".
   - protonmail Dq2jKc4: a frozen example timed out under modern fake timers, which was the right signal. The agent switched its copies to legacy timers.
   - protonmail h48StEN: the agent named the risk ("a test that expects the fetch in the same dispatch may not see it") but no example pinned it.
2. **A compile error was never seen (4 losses):** flipt-c188284, flipt-3d5a345 x2 and vuls. Every build was cut off, by the env-bug timeout, an offline go.sum or slow Go builds. A per-edit type check (T0) would have caught each one if a build had finished.
3. **Verify demanded something the environment could not give, and the agent broke a correct fix (1 loss):** qutebrowser. The bug-class ticket required a repro test, and the full suite failed for X-server reasons. The agent's own repro test then led it to remove the correct `deleteLater()`.
4. **The examples step was skipped:** protonmail 7qExCXj. Only the existing 12 tests ran, and they do not cover the new behaviour.

## Wins that the factory caused (3 of 13 wins; the other 10 are variance or infra)

ansible-d33bed ZuyfpJw, vuls Ssbd6Bq and protonmail 3Pv6caq: in each one, a frozen spec-derived example pinned the behaviour that the hidden test checks and that baseline got wrong (object identity, the `getDistro()` setup, a fetch inside the same dispatch). protonmail 3Pv6caq and h48StEN are the same task in different runs: the example decided the outcome.

## What T0, T1 and a completion condition would have caught (13 losses)

- T0 (lint and type check): yes 3, unclear 1, no 9.
- T1 (nearby tests): yes 3, unclear 1, no 9.
- Completion condition on a real check: yes 2, unclear 3, no 8.

Most losses pass every check the repository already has. **The lever is the spec-to-example step, not faster checks.**

## Per-trial table

| kind | run | trial | class | refuter | factory effect | T0 | T1 | CC |
|---|---|---|---|---|---|---|---|---|
| loss | quality3 | element-hq__element-web__izJWow5 | killed_cap_timeout_or_lease | kept | neutral | no | unclear | unclear |
| loss | quality3 | element-hq__element-web__mpeGVXA | infra_or_harness | kept | neutral | no | no | no |
| loss | quality3 | flipt-io__flipt-3d5a345__pcK5CXT | killed_cap_timeout_or_lease | kept | neutral | yes | yes | no |
| loss | quality3 | flipt-io__flipt-c188284__t3NHcvo | wrong_solution_no_check_signal | kept | neutral | yes | yes | yes |
| loss | quality3 | flipt-io__flipt-cd18e54__U2YERNv | wrong_solution_no_check_signal | kept | neutral | no | no | no |
| loss | quality3 | future-architect__vuls__Ae8NPuZ | wrong_solution_no_check_signal | kept | neutral | unclear | no | no |
| loss | quality3 | protonmail__webclients__h48StEN | wrong_solution_no_check_signal | kept | neutral | no | no | no |
| loss | quality3 | qutebrowser__qutebrowse__ENyUkAz | other | kept | hurt | no | no | no |
| loss | hard51-r | ansible__ansible-de5858__WCNarye | verify_passed_but_wrong | kept | hurt | no | no | no |
| loss | hard51-r | flipt-io__flipt-3d5a345__w5GzfZj | killed_cap_timeout_or_lease | kept | neutral | yes | yes | yes |
| loss | hard51-r | flipt-io__flipt-cd18e54__gz5M545 | wrong_solution_no_check_signal | kept | neutral | no | no | no |
| loss | hard51-r | protonmail__webclients__Dq2jKc4 | verify_passed_but_wrong | kept | neutral | no | no | unclear |
| loss | hard51-r | protonmail__webclients__7qExCXj | wrong_solution_no_check_signal | kept | not_used | no | no | unclear |
| win | quality3 | ansible__ansible-c1f2df__HS6xFbu | variance_same_approach | - | neutral | no | no | no |
| win | quality3 | ansible__ansible-d33bed__9h3cNHN | variance_same_approach | - | neutral | no | no | no |
| win | quality3 | ansible__ansible-de5858__JukFzVz | variance_same_approach | - | not_used | no | no | no |
| win | quality3 | element-hq__element-web__V8oj6BU | infra_or_harness | - | neutral | no | unclear | no |
| win | quality3 | gravitational__teleport__y8txWyH | infra_or_harness | - | not_used | no | no | no |
| win | quality3 | internetarchive__openli__PiKU8b3 | variance_same_approach | - | neutral | no | no | unclear |
| win | quality3 | internetarchive__openli__FfwB8zp | variance_same_approach | - | neutral | no | no | no |
| win | quality3 | internetarchive__openli__m5bhNdC | variance_same_approach | - | neutral | no | no | no |
| win | quality3 | protonmail__webclients__fBjkhRx | variance_same_approach | - | neutral | no | unclear | no |
| win | hard51-r | ansible__ansible-d33bed__ZuyfpJw | other | - | helped | no | no | no |
| win | hard51-r | element-hq__element-web__5F97Mc5 | variance_same_approach | - | neutral | no | no | no |
| win | hard51-r | future-architect__vuls__Ssbd6Bq | other | - | helped | no | no | unclear |
| win | hard51-r | protonmail__webclients__3Pv6caq | other | - | helped | no | no | unclear |
