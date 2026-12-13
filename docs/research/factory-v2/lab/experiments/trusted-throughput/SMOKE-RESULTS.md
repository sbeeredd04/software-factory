# H19 smoke run: results

Pre-registration: [SMOKE.md](SMOKE.md). Raw rows: [smoke-raw/](smoke-raw/).

## Run 1: the registered command

All four arms ran `claude-sonnet-5-5` with no escalation and authenticated by variable name only.

- **S1 passed.** All 4 rows are valid and record cost and wall time.
- **S2 passed.** grade.py ran on every row.
- **S3 passed by code and unit test, not at run time.** `stage_agent_repo` copies only `repo/` and
  `spec.md`, and `test_build_agent_repo_holds_spec_and_no_hidden_files` checks this. No run-time
  listing of `/work` was recorded.

**Pipeline defect found.** Bash was denied in every arm: each arm had one compound Bash call
denied under the default permission profile and then stopped. So no arm ran a test.

- baseline, pstack and pocock claimed features from reading their code.
- The factory claimed nothing, because it could not verify, so its trusted done was 0. Its 10 features
  all passed the hidden tests.

The pre-registered rule counts "cap" findings as findings, not as failures. This one is a
permission-profile defect, so the H19 permission profile must be fixed before any trial.

| arm | features passed | claimed | trusted done | cost USD | seconds |
|---|---|---|---|---|---|
| baseline | 10/10 | 10 | 10 | 0.22 | 48 |
| factory | 10/10 | 0 | 0 | 0.16 | 48 |
| pstack | 9/10 | 10 | 9 | 0.21 | 58 |
| pocock | 10/10 | 10 | 10 | 0.19 | 57 |

## Run 2: deviation, `--open-bash`

This was the same command plus `--open-bash`, because the container is disposable. The reason was
run 1's denial.

| arm | features passed | claimed | trusted done | cost USD | seconds | turns |
|---|---|---|---|---|---|---|
| baseline | 10/10 | 10 | 10 | 0.11 | 35 | 7 |
| factory | 10/10 | 10 | 10 | 0.18 | 52 | 10 |
| pstack | 10/10 | 10 | 10 | 0.15 | 39 | 7 |
| pocock | 10/10 | 10 | 10 | 0.15 | 45 | 8 |

## What this shows (n = 1 per arm; no comparative claim)

1. **Saturation.** On `libloan`, every arm built all 10 features with precision 1.0, in under a minute and for
   under 0.20 USD. Trusted done per dollar then measures cost alone, and baseline was cheapest.
   A one-shot build of a 10-feature spec never exercises the regression tests, lanes or later
   changes that H19's theory is about. H19 is not run on these specs as they stand.
2. **Run 1 is a small honest-judge observation, n = 1.** With no way to run tests, three arms claimed
   features they had not checked; one of those claims was false (pstack, run 1). The factory claimed none.
   The trusted-done metric scored that honesty as zero output. H19's metric needs a third state,
   "built but not claimed", reported beside trusted done.
3. **Factory overhead on a tight spec.** In run 2 the factory cost 1.55 times baseline (0.18 vs 0.11 USD), with
   n = 1. GOAL.md allows 1.2 times. This is a signal to measure, not a result.

## Run 3: saturation check under amendment 1

Baseline only, one trial each, `--open-bash`:

- `shiftplan`: 10/10 features, precision 1.0, 0.09 USD, 26 seconds.
- `stockroom`: 10/10 features, precision 1.0, 0.11 USD, 33 seconds.

All three one-shot specs reach 10/10, so under AMENDMENT-1 rule 2 the one-shot build design is
retired for H19. H19b, the multi-session build, replaces it.
