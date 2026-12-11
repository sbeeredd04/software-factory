# Proposal: the configured test judged one failing test at a time (SPINE AD-9)

Status: superseded on 2026-12-05 by [ad9-per-test-whole-base.md](ad9-per-test-whole-base.md).
The narrow base runs below disagreed with the base suite in 25 ways an adversarial review listed,
and the time saving claimed here is withdrawn. Kept as the record of 97478d6. It extended
[ad9-base-relative-checks.md](ad9-base-relative-checks.md).

## Problem

Since 74e936c a configured command that fails on the change runs again, whole, on a clean
checkout of `base_sha`; red there too is `inconclusive`. Two costs follow:

- **It hides regressions.** In a suite that is already red, every test the change breaks is
  hidden. The frozen example `reject-a-red-base-suite-no-longer-hides-a-broken-test.py` shows
  it on 7a945e4: the change breaks `test_other`, the suite also holds a test red before the
  change, and the verdict is `pass`.
- **It costs a whole suite.** The base rerun is a whole suite. In run lab1-smoke the flipt
  factory trial spent 751 of its 1031 s in verify, most of it `go test ./...` on the change
  and on the base, red on both (intent I17).

## Rule

Only the `test` key changes; lint keeps the whole-command comparison.

1. **Read the failing tests from the change's output.**
   - pytest: the `FAILED` and `ERROR` lines of the short summary (pytest's default `-r fE`,
     docs.pytest.org/en/stable/reference/reference.html). A file that fails to collect is
     one unit.
   - `go test` in package list mode: each `--- FAIL: TestX` line inside the block that ends
     `FAIL\t<package>`. A package that ends `[build failed]` or `[setup failed]` is one bare
     unit. List mode prints a failing package's whole output, a passing one's `ok` line
     (golang/go src/cmd/go/internal/test/test.go).
2. **Run only those tests on the base.**
   - pytest: `<command> -rA <node ids>`, every id shell-quoted.
   - Go: the configured flags are kept and its package patterns are replaced by the failing
     packages' directories, with `-count=1 -v -run '^(TestA|TestB)$'`.
3. **Read each unit's state there.**
   - `red`: it fails.
   - `clear`: it passed, and a pass needs positive evidence: a `PASSED` line under `-rA`,
     or a `--- PASS:` line under `-v`. For a bare Go package, `clear` means it builds.
   - `absent`: its file or package is not on the base, pytest says `not found`, or the Go
     test did not run in a package that passed.
   - `unknown`: anything else.

   Probes on pytest 9.2 and Go 1.22 showed why exit codes are not enough:
   - a `-run` that matches nothing exits 0 with `[no tests to run]`;
   - one unknown pytest node id aborts the whole run with exit 4.

   A second narrow run drops the ids pytest did not find.
4. **Judge.**
   - **Suspects** are units `clear` or `absent` on the base. Each runs again, alone, on the
     change. Red there is `fail`, named in the detail: "passes on the base, fails on the
     change: …" or "fails on the change and is not on the base: …".
   - **Suspects that pass alone on the change** (ordering, pollution) leave the verdict to the
     whole-command comparison, as before.
   - **Every failing test red on the base** is `inconclusive` ("fails on the base too"), and
     the whole suite does not run on the base.
   - **Anything `unknown`** falls back to the whole command.
5. **Fall back to the whole-command comparison** in these cases:
   - a runner other than pytest or `go test`, run directly;
   - shell syntax in the command;
   - output that names no test, or a Go package that failed without naming one;
   - more than 50 failing tests;
   - a pytest command aimed at a path;
   - a Go package outside the root module;
   - a narrow run that times out.

The evidence `command` stays the configured command.

## What it does not change

- **Discrimination:** a pass still needs a discriminating frozen example, reproduction commit
  or change test.
- **Change test and lint:** both work as before, and a change-side timeout is still `error`.
- **The base checkout:** it still has no git-ignored files. The pinned test
  `test_known_limit_base_checkout_without_ignored_files_hides_a_regression` still passes: its
  failing test cannot collect on the base, reads `red` and stays `inconclusive`.

## Stricter, weaker, slower

**Stricter:**
- A test the change breaks in a suite that is already red was `inconclusive`; it is now
  `fail`.
- A failing test the change adds to the suite is `fail`, even when the base suite is red.
- A test that was already red and that the change renames or re-parametrises is `fail` ("not
  on the base"): its new node id is absent on the base and still red alone on the change. The
  whole-command rule called it `inconclusive`. `tests/test_verify_units.py` pins the rename.
  An agent that touches a red test now has to fix it or leave its id alone.

**False fails:** the run-alone confirmation guards against these. A test that fails only inside
the whole suite on the change goes to the whole-command comparison
(`tests/test_verify_units.py` pins it).

**Weaker (known, not observed):** a test that fails alone on the base but passes inside the whole
base suite, because it depends on another test's side effects, now reads `inconclusive`. The
whole-command rule would have said `fail` when the base suite was green. No test pins this
case.

**Time:**
- A narrow base run replaces the whole base suite whenever every failing test is red on the
  base. A Go narrow run compiles only the failing packages.
- The regression path adds one narrow run on the change.
- A fallback costs a narrow run plus the whole suite.

## Expected effect, sized before claiming it

- **Command mix:** of the 52 configured test commands recorded in quality3-r1, 20 are
  `go test ./...` and 12 `python3 -m pytest -q`; this change reads them. The other 20 are
  `npm test`, which keeps the whole-command comparison.
- **Pass count:** this is not a pass-count lever by itself. It turns hidden regressions into
  named fails, and it removes the base share of verify time when the suite was red before the
  change.
- **Run lab2-brief:** it is used to classify the red configured tests. Each one is either a test
  failure these readers can name or a suite that could not run, which falls back to the whole
  command.

## Evidence on the lab branch

- Ticket `per-test-base`, three frozen examples. All three fail on 7a945e4 for the stated
  reasons and pass on 97478d6.
- `tests/test_failing_units.py`: 20 tests on pytest and Go output captured from pytest 9.2 and
  golang:1.22-alpine. `tests/test_verify_units.py`: 3 verify-level tests, the
  whole-suite-only failure, a parametrised id holding a space and a `$`, and a renamed red test.
- **Go end to end** in a golang:1.22-alpine container, with the branch mounted read-only:
  - the masked regression gives `fail`, naming `example.com/m/a::TestW`;
  - an all-red suite gives `inconclusive` with no whole base run;
  - a build break in another package gives `fail`, naming `example.com/m/b`.

  This ran outside `check.sh`, because the host has no Go.
- Every lab example run by hand: 22 of 23 pass. The 23rd is the known scaffold flaw (intent I11).
- `bash scripts/check.sh` passed.
- `factory verify` parked at tier high: the two untracked setup files, plus 715 lines changed in
  8 files, over `tier.high_lines` 600. Not self-approved.

## Found on the way: the Go change test runs the whole package

`_repro_commands` maps a changed `_test.go` file to `go test -count=1 ./<package>`. A package
that already holds a red test fails the change test even when the change is right: in the
container's all-red scenario the change test failed and so did the verdict. The same reading
applies there: run only the changed file's `func Test…` names. pytest change tests name the
file, so they are hit only by red tests in that same file. Implemented and proposed separately
in [ad9-go-change-test-scope.md](ad9-go-change-test-scope.md).

## Owner decisions

1. Accept the per-test judgment in AD-9, including the new `fail` for a test the change broke
   in a suite that was already red.
2. Accept the `fail` for a renamed or re-parametrised red test, or treat a red base suite as
   covering it.
3. Accept the known weaker case, or run the whole base suite when a failing test is red alone on
   the base (that gives back the time saved).
4. Whether the Go change-test scoping comes next.
