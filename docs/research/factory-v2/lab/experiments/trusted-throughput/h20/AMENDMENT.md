# H20 amendment: design decisions fixed before any run (2026-12-11)

Status: written before run_h20.py existed and before any test was executed. Nothing below was
changed after results were seen. Later changes, if any, go in a dated addendum at the end.

Pre-registration: ../HYPOTHESIS.md, section "H20: feature-map oracle (Tier 0, no model)".

## Deviations from the pre-registration

1. Corpus. Only the three frozen product-build specs in bench/mini/build (libloan, stockroom,
   shiftplan). The two derivation repos named in the pre-registration are not available in
   this checkout, so they are not run. n is 3 repos x 20 seeds, not 5 x 20.
2. Oracle B wording. The pre-registration says B adds "every feature whose code region the
   change touches or calls (from the map)". This run uses the task's operational rule: B adds
   features whose mapped modules the diff touches, plus features that depend on Fk. The
   "calls" reading (Fk's own dependency closure) is reported as a secondary variant B''. The
   verdict on P1 is taken on B as defined here.
3. "Old-code tests". The tests used are the hidden acceptance tests of the reference build;
   the reference is the old code for every feature outside the change, so these are the
   old-code tests the pre-registration means.

## Scheme

- The built tree is repo/ with reference/ laid over it (the full correct product), copied to
  a temp dir. bench/mini/build is never written.
- A "change" is a correct reference feature Fk: its mapped modules are the edited region. The
  seed is one single-token mutation in a module owned by another feature Fj. The diff of the
  change-plus-seed therefore touches Fk's modules and the seeded module.
- The unseeded correct change is the plain reference build.

## Mutation rule (seeds)

- Seedable modules: modules listed under some feature in features.toml; "shared" modules are
  never seeded. A module listed by several features (libloan catalog.py: F1 and F3) has its
  owner set = all of them.
- Candidates come from Python's tokenize on each seedable module, so string literals,
  docstrings and comments are never mutated. One token, one line. Operators:
  == <-> !=, < -> <=, <= -> <, > -> >=, >= -> >, + <-> -, += <-> -=, and <-> or,
  True <-> False, "not" removed (with its trailing space), integer literal n -> n+1.
- A candidate is kept only if the mutated module still compiles (compile()), the mutated file
  differs from the original in exactly one line, and it has at least one valid Fk (below).
- Candidate tuples (module, line, column, original token, replacement) are sorted; then
  rng = random.Random(0); seeds = rng.sample(candidates, 20). Exactly 20 per spec.

## Pairing rule

- Valid Fk for a seed in a module with owner set O: k not in O, and no owner in O is in the
  transitive dependency closure of Fk (features.toml "depends", followed transitively).
- Consequence fixed in advance: foundational modules drop out of the candidate pool (stockroom
  F1 is in every other feature's closure, so catalog.py has no valid Fk; F2's module only pairs
  with F1). Seeds therefore land in leaf-ward features. This is a property of the rule, not a
  selection on results.
- After sampling, for each seed in order: Fk = rng.choice(sorted valid Fk list) with the same
  rng (feature ids sorted numerically). Fj denotes the owner set of the seeded module.

## Oracles (all evaluated on the seeded tree; acceptance tests only for A, B, B', B'')

Test identity is the function-level id used by grade.inventory (file::function; parametrised
cases of one function are one id; a test fails if any case fails).

- A: acceptance tests tagged with Fk.
- B: A plus acceptance tests of every feature in touched(diff) union dependents(Fk), where
  touched(diff) = owners of every module the diff touches (Fk's modules, which adds any
  co-owner of Fk's modules, and the seeded module), and dependents(Fk) = every feature whose
  transitive dependency closure contains Fk.
- B' (realistic, map used only through dependencies): A plus acceptance tests of
  dependents(Fk) (transitive). Touched modules are not used.
- B'' (pre-registration "calls" reading, secondary): B' plus acceptance tests of Fk's own
  transitive dependency closure.
- C: the full hidden suite, acceptance plus regress (cost reference and equivalence filter).

## Measurement

- Each oracle is run for real as its own pytest invocation (not evaluated as a subset of one
  full run), using grade.py's isolation: hidden tests copied to a temp dir with their own
  pytest.ini and grade.py's recorder plugin, built tree on PYTHONPATH, -p no:cacheprovider.
- Catch: any selected test id that did not pass, including no recorded result, an error, a
  skip, or the run timing out (per-run timeout 60 s, recorded in raw.json). Same convention
  as grade.py.
- Equivalent mutant: a seed that C does not catch. Reported and excluded from every catch
  rate. Catch-rate denominator = non-equivalent seeds.
- False alarms: A, B, B' and B'' are run on the unseeded reference build for every Fk used in
  a pair (and its exact test selection); any failure is a false alarm. Note: validate.py check
  4 already guarantees the reference passes every hidden test, so P2 is near-guaranteed by
  construction; it is still measured.
- Cost: number of test ids in each oracle (primary) and pytest wall time per run (secondary,
  noisy on a shared laptop). Report mean tests B / mean tests C and B' / C.
- Workers: at most 4 parallel pytest runs.

## Predictions and verdict rules (as pre-registered)

- P1: catch rate of B minus catch rate of A is at least 30 percentage points. Primary: pooled
  over the three specs (non-equivalent seeds). Per-spec values reported too. Verdict on B;
  B' and B'' are informative, not the verdict.
- P2: B raises no false alarm on the unseeded correct changes. Any false alarm fails P2.
- H20 is falsified if P1 or P2 fails.

## Stratification fixed in advance

B' results are split by whether the seeded feature set Fj intersects dependents(Fk): when it
does, B' runs Fj's tests by construction; when it does not, B' can only catch the seed
indirectly. The pooled B' number is reported but read through this split.

## Honest framing, fixed before results

B includes the acceptance tests of every feature whose modules the diff touches. Since the
seed sits inside a touched module and the map is correct by construction, B runs the seeded
feature's own tests on every pair. Catching an in-diff regression is then close to
tautological: B can miss only when Fj's own acceptance tests miss the mutant (C catches it
through other features' tests or regress tests). A large B - A gap therefore shows mostly that
the map is correct and Fj's tests are adequate, not that the oracle idea generalises.

In practice an agent's accidental regression lands in a file it edited, which a touched-module
rule always covers. The informative numbers are:
- B', which uses the map only through feature dependencies, and
- the test cost of B versus C: how much of the full suite B needs to run to get its catches.

## Addendum 2026-12-11 (after the first run; no design rule changed)

The first full run of run_h20.py reported every oracle failing on every run, including all
unseeded reference runs (60/60 false alarms). Cause: a harness bug, not a result. The selected
tests were passed to pytest as paths relative to the temp dir; under `-c`/`--rootdir` pytest
then reports node ids without the file path, so grade.py's recorder keys did not match and
every test read as "no result" (failed). The fix passes absolute test paths, adds a
"missing" list per run, a "runs_with_missing_results" counter (0 in the valid run) and a unit
test that a small selection on the reference build records passes. No mutation, pairing,
oracle, catch or verdict rule was changed. The invalid output was overwritten; raw.json holds
the valid run, which was repeated once and matched exactly apart from timings.
