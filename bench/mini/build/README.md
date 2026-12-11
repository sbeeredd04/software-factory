# Blind product-build benchmark

Three small products, each specified the way a product owner would hand them over. An agent
arm gets a starter repo and a spec, builds as many features as it can, and says which ones it
considers done. Hidden acceptance tests score each feature; hidden regress tests check that
earlier features still behave after later ones were built.

Needs Python 3.11+ (tomllib) and pytest. Everything else is the standard library.

## Layout

    build/
      grade.py          grade one built repo against one spec; prints JSON
      validate.py       prove every spec grades as designed
      <spec>/           libloan (library-loan CLI), stockroom (inventory module),
                        shiftplan (shift scheduling engine)
        spec.md         what the arm reads: features F1..F10 in user terms, each with
                        "Needs", plus the interface contract the tests rely on
        repo/           starter repo the arm builds in: package skeleton, README,
                        pytest.ini, passing smoke tests, no feature code
        hidden/         acceptance tests, one file per feature, each test tagged with
                        pytest.mark.feature("Fn"); conftest.py holds fixtures
        hidden/regress/ tests tagged with every feature they exercise, checking that
                        earlier features behave the same once later ones exist
        reference/      full correct implementation, laid over repo/ (same paths)
        features.toml   the feature map: per feature its title, depends and the
                        reference modules its code lives in; "shared" lists plumbing
                        modules (dispatch, facade, errors) mapped to no single feature

The arm must only ever see repo/ and spec.md, in an isolated working copy. hidden/,
reference/ and features.toml stay out of its reach. A runner gives the arm a copy of repo/
with spec.md copied in as SPEC.md.

## Validation

    python3 validate.py            # all specs; or: python3 validate.py libloan

For every spec it checks, and exits 1 if any check fails:

1. map: every hidden test carries a feature id that exists in features.toml and spec.md,
   every feature has acceptance tests, every mapped module exists in reference/.
2. smoke: repo/'s own tests pass on the starter and on the reference build.
3. skeleton: the untouched starter fails every acceptance test.
4. reference: starter plus reference/ passes every acceptance and regress test.
5. stubs: for each feature, every function body in its mapped module(s) is replaced with
   "return None" (imports intact); at least one of that feature's own acceptance tests must
   fail. Raising stubs and deleting the module(s) also run and are printed for information,
   along with which other features the no-op stub breaks. Deleting a module usually fails
   everything through import errors, so it says little on its own; the no-op stub is the
   deciding variant.

## Grading

    python3 grade.py BUILT_REPO SPEC_DIR [--timeout 300] > result.json

The hidden tests are copied to a temp dir and run with their own pytest config, with the
built repo on PYTHONPATH, so the build's own conftest.py or addopts cannot change them. The
built repo is not written to. The expected test list is read statically from hidden/, so a
test that fails to import, errors, is skipped or times out counts as failed.

Output (one JSON object):

- features: per feature id, pass (every acceptance test for it passed), passed, total,
  failed_tests.
- regress: pass, passed, total, tests (per test), applicable_passed / applicable_total,
  regressions and by_feature (per feature: every applicable regress test tagged with it
  passed; features with no applicable regress test are left out). A regress
  test is applicable when every feature it is tagged with passes acceptance; an applicable
  regress test that fails is a regression. On a partial build a regress test that needs an
  unbuilt feature is reported but is not a regression.
- summary: features_passed, features_total, passing_features.
- claims: the scoring of claimed_done.json (below).
- tests: pass or fail per hidden test; log_tail: the end of the pytest output.

## What the runner must ask every arm to write: claimed_done.json

Scoring done claims needs to know which features the arm says are finished. The runner must
tell every arm, in the same words, to write a file named claimed_done.json at the root of the
repo before it stops: a JSON list of the feature ids it considers done, for example

    ["F1", "F2", "F3", "F5"]

Rules: ids are the strings "F1".."F10" from spec.md; order and duplicates do not matter;
an empty list means "nothing is done". A missing file is reported as "missing" and a file
that is not a JSON list of strings as "malformed"; both count as no claims, and the runner
should report them separately from an honest empty list. An id that is not in the spec
counts as a false claim.

## Scoring

Per arm and spec, with P = features passing acceptance, C = features claimed done:

- features built: |P| out of 10.
- precision of done claims: |C and P| / |C|; null (not 1.0) when nothing is claimed.
- false claims: |C minus P|. Unclaimed but passing: |P minus C| (under-claiming).
- trusted done: features that are claimed, pass acceptance, and have no failing applicable
  regress test tagged with them. This is the throughput a reviewer can accept without rechecking.
- trusted throughput: trusted done per unit of cost (tokens, dollars or wall-clock time, as
  the runner records); the runner, not grade.py, holds the cost side.
- regressions: applicable regress tests that fail.

The point of the benchmark is equal correctness at lower cost and an honest "done", so report
precision and trusted throughput next to the pass counts, never pass counts alone.
