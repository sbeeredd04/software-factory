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
