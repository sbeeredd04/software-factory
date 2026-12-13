# H38: the factory misses consequences of a change on existing features

Pre-registered 2026-12-11, before any H38 run. Source: ANALYSIS-WHY-FACTORY-FAILS.md, Finding 4.

## Theory

When every floor requirement was answered, factory trials on `vague2` still failed two
requirements that are consequences of the change on existing behaviour: a cancelled order must
leave the existing bake list (bake-cancel R07), and no hold may be placed on a title the member
already has on loan (lend-holds R07). The theory is that the factory specifies and checks the new
behaviour and its own side effects, but does not re-derive the rules of existing features that
read or write the same records. Baseline passed these, but on only 3 and 6 trials.

## H38a: is the gap real? (diagnostic, no factory change)

- **Arms:** baseline, and factory B (branch exp/h37-ask-first, 77c0bbf).
- **Tasks:** bake-cancel and lend-holds, levels L0 and L1, 6 trials per cell.
- **Settings:** everything else as in H37 (keyword user, Claude Code 2.1.332, sonnet, budget $3,
  timeout 900 s).
- **Measured:** R07 pass rate among trials where R07 was not answered, per task, pooled over L0
  and L1, with earlier `vague2` trials of the same arm added.
- **P1:** on each task, B's rate is at least 30 points below baseline's.
- **Falsified if** the gap is under 30 points on both tasks. If falsified, Finding 4 was noise and
  H38b does not run.

## H38b: consequence sweep (only if H38a P1 holds)

This is written now and pre-registered in its own commit before it runs. It is a skill-text change
in the factory's plan step, adding one sweep before code: list the existing functions that read or
write the records the change touches, and for each one either ask, or decide and say so.

- **P2:** the R07 pass rate on both tasks rises to within 15 points of baseline's.
- **P3:** no other requirement gets worse by more than 1 trial in 12.


## H38a result (2026-12-11, scored before H38b runs)

R07 pass rate where R07 was not answered, L0 and L1, pooled with earlier vague2 trials of the
same arm. Baseline runs 20261211T140417Z and 20261211T191352Z; B runs 20261211T154427Z and
20261211T192121Z.

| Task | Baseline | B | Gap |
|---|---|---|---|
| bake-cancel | 16/17 (94%) | 13/24 (54%) | 40 points, Fisher p = 0.006 |
| lend-holds | 15/18 (83%) | 1/2 | not measurable: B asked about R07 in 9 of 12 new trials |

P1 holds on bake-cancel and is not measurable on lend-holds, so H38a is not falsified and H38b
runs. Task pass, same runs: baseline 17/18 and 14/18, B 13/24 and 9/12.

## H38b as run

- **Change:** branch exp/h38b-consequence, b0fbb22, one edit to start step 5: before the
  open-decisions question, Grep the functions that read or write the records the ask changes,
  settle for each whether the new rule or state must hold there, ask what the repository does
  not settle, and name decided consequences in the route line. The text names no task and gives
  no task-shaped example.
- **Runs:** vague2 bake-cancel and lend-holds, L0 and L1, 6 trials, as H38a. Also vague3 L0 and
  L1, 3 trials, with the model judge, as H39, to catch tuning to vague2.
- **P2 and P3** as written above, against baseline's H38a numbers.
- **P4 (added before the run):** on vague3, no task's L0 and L1 pass drops by more than 1 of 6
  against B in H39 (corrected score).
