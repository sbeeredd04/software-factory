# H20 results: feature-map oracle (Tier 0, no model)

Run 2026-12-11. Design: AMENDMENT.md (fixed before the run, plus one dated addendum for a
harness bug). Raw data: raw.json. Code: run_h20.py, tests: test_run_h20.py.

## Verdicts

| Prediction | Rule | Measured | Verdict |
|---|---|---|---|
| P1 | catch(B) - catch(A) >= 30 points | pooled +96.3 points (B 54/54 = 100%, A 2/54 = 3.7%) | holds |
| P2 | B raises no false alarm on the unseeded correct change | 0/60 (A, B', B'' also 0/60) | holds |

H20 is not falsified on this corpus. Read the caveats before quoting it: the P1 margin is
mostly built into the design (see "What the numbers mean").

## Numbers

Seeds: 20 per spec, 60 in all. Equivalent mutants (C does not catch): 6, excluded.
Catch rates are over the 54 non-equivalent seeds.

| Spec | non-equiv | A | B' | B'' | B | C | B - A | B' - A |
|---|---|---|---|---|---|---|---|---|
| libloan | 19 | 0.0% | 36.8% | 36.8% | 100% | 100% | +100.0 | +36.8 |
| stockroom | 18 | 0.0% | 38.9% | 38.9% | 100% | 100% | +100.0 | +38.9 |
| shiftplan | 17 | 11.8% | 70.6% | 70.6% | 100% | 100% | +88.2 | +58.8 |
| pooled | 54 | 3.7% | 48.1% | 48.1% | 100% | 100% | +96.3 | +44.5 |

B' (map used only through feature dependencies), split as pre-declared:

| Stratum | n | A | B' | B |
|---|---|---|---|---|
| seeded feature is a dependent of Fk | 13 | 0% | 100% | 100% |
| seeded feature is not a dependent of Fk | 41 | 4.9% | 31.7% | 100% |

B'' (adds Fk's own dependency closure, the pre-registration's "calls" reading) caught nothing
B' missed: the pairing rule forbids the seed from sitting in Fk's closure.

Test cost (mean function-level test ids per oracle run; wall time is noisy and the suites are
tiny, so the counts are the cost signal):

| Spec | A | B' | B'' | B | C | B / C | B' / C |
|---|---|---|---|---|---|---|---|
| libloan | 4.7 | 20.4 | 32.9 | 26.7 | 64 | 0.42 | 0.32 |
| stockroom | 5.6 | 21.5 | 34.4 | 24.9 | 64 | 0.39 | 0.34 |
| shiftplan | 6.2 | 36.5 | 39.5 | 41.3 | 56 | 0.74 | 0.65 |
| pooled | 5.5 | 26.1 | 35.6 | 31.0 | 61.3 | 0.51 | 0.43 |

Mean seconds per seeded run, pooled: A 0.18, B' 0.25, B 0.28, C 0.40 (3 workers, shared laptop).

Other counts: timeouts 0; runs with a missing test result 0; B missed no seed that C caught.
Post hoc (computed from raw.json, not by run_h20.py's summary): in 52 of 54 caught seeds, B's
failing tests include one tagged with the seeded feature (`seeded.B.failed` against the
grade.inventory feature tags). The equivalent-mutant notes below and the B' mechanism
classification are post hoc in the same way.

Seeds C does not catch (excluded as "equivalent" per the amendment; not checked by hand for
true equivalence):

- libloan #12, fees.py: `member.get("balance_cents", 0)` to `1`
- stockroom #2, snapshot.py: `json.dumps(..., indent=2)` to `indent=3` (formatting only, likely equivalent)
- stockroom #3, transfers.py: `if count > 0` to `>= 0` in the per-location listing
- shiftplan #0, shifts.py: `not isinstance(role, str) or not role.strip()` to `and`
- shiftplan #4, autofill.py: `while len(...) < shift["needed"]` to `<=`
- shiftplan #18, rest_rule.py: `if other_end <= start` to `<`

Some of these, shiftplan #0 and #4 in particular, look like real behaviour changes that the
hidden suite does not test, rather than true equivalents. They are a test-adequacy gap that
every oracle shares, so they leave the A, B and B' comparison unchanged.

## What the numbers mean

- B's 100% is near-tautological, as the amendment said in advance. B always includes the
  seeded feature's own acceptance tests, because the seed sits in a module the diff touches
  and the map is correct. B can miss only where those tests miss and other tests catch; that
  never happened here. The informative content of P1 is "a correct map plus per-feature tests
  catch every in-diff out-of-scope regression the full suite catches", not that the map finds
  regressions an agent would not know to look for.
- A is near zero by construction too: the pairing rule puts the seed outside Fk's dependency
  closure, so Fk's tests rarely execute the seeded code. A real change's own tests would
  catch more when the regression sits in code the change calls.
- B' is the informative oracle and it is not the verdict oracle. Using the map only through
  "who depends on Fk", it catches 48% pooled, +44.5 points over A. Read through the
  pre-declared split, most of that margin is built in. When the seeded feature is a dependent
  of Fk, B' runs its tests by construction and catches 13 of 13. In the stratum that tests
  the idea, where the seeded feature is not a dependent of Fk, B' gains +26.8 points pooled
  (31.7% vs 4.9%, 41 seeds). Per spec that is +14.3 for libloan (2/14 vs 0/14), +8.3 for
  stockroom (1/12 vs 0/12) and +53.4 for shiftplan (10/15 vs 2/15). Only shiftplan clears 30
  points on its own. Its result comes mostly from seeds in the foundational F1/F2 modules,
  which every later feature runs, and from same-line clustering (see Deviations).
- Mechanism of B' catches in the non-dependent stratum, classified post hoc from raw.json
  (`seeded.Bp.failed`, with each failing test's feature tags compared with features.toml).
  There were 13 such catches. In 12 of them, a failing test belongs to a dependent of Fk that
  also depends on the seeded feature: a shared dependent such as shiftplan F3 (which needs F1
  and F2), stockroom F7 (which needs F4 and F5) or libloan F4 and later (which need F1 and F2).
  The other one, shiftplan #11 (a rest_rule.py seed, Fk = F6), was caught only by F6's own
  tests. That is coupling the map does not record: F6 does not depend on F10. Shiftplan #15
  was caught both ways.
- Cost: B gets C's catches while running about half of C's tests (0.51 pooled; 0.39 to 0.74 per
  spec). With full suites under one second here, the saving is in proportion only; it says
  nothing about absolute time on a large repo.

## Deviations

1. Corpus: 3 product-build specs only; the two derivation repos in the pre-registration were
   not available. n = 60 seeds, not 100.
2. B follows the task's rule (touched modules plus dependents of Fk), not the
   pre-registration's "touches or calls"; the "calls" reading is reported as B''.
3. Seeds were sampled as tokens, not as lines. The task asked for a "sorted list of candidate
   lines". The amendment fixed sampling over (module, line, column, token) tuples, so a line
   with several mutable tokens is more likely to be picked, and the same line can be seeded
   more than once. Distinct seeded lines: libloan 18/20, stockroom 19/20, shiftplan 13/20
   (shiftplan shifts.py:32 four times, roster.py:14 three times, roster.py:5 and
   rest_rule.py:15 twice each). Among non-equivalent seeds the distinct lines are 17, 17 and 12,
   so shiftplan's effective n is about 12, not 17. Seeds were not resampled after the results.
4. Harness bug in the first run (see the AMENDMENT.md addendum); fixed without changing any
   rule; the valid run was repeated and matched exactly apart from timings.

## Caveats

- Seeds are single-token mutants chosen by a pairing rule that removes foundational modules
  (stockroom catalog.py has no valid pair; stockroom receiving.py pairs only with F1). The mix
  of modules is a property of the rule, not of where agents' regressions land.
- The map is the benchmark's own, correct by construction. A real map drawn from an agent's
  repo can be wrong or stale; this run does not measure that.
- Tests run on the reference build only, which validate.py already proves passes every hidden
  test, so P2 was near-guaranteed. Zero false alarms here says nothing about flaky tests.
- Small suites (56 to 64 tests per spec), three Python CLI or library specs, one author. No
  confidence intervals are given; with 54 seeds and rates of 0 or 1, the per-spec numbers are
  descriptive.

## Reproduce

    cd docs/research/factory-v2/lab/experiments/trusted-throughput/h20
    python3 -B -m pytest -p no:cacheprovider --rootdir . -q test_run_h20.py
    python3 -B run_h20.py --workers 3 --out raw.json
