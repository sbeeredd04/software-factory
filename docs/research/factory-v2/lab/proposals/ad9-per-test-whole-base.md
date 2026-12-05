# Proposal: a red configured test judged against the whole base run (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in 9d051f8, f9a04c2 and
83a6e18. It supersedes [ad9-per-test-base.md](ad9-per-test-base.md) (97478d6) and extends
[ad9-base-relative-checks.md](ad9-base-relative-checks.md). SPINE is not edited until the owner
accepts.

## Problem

Under the base-relative rule (74e936c), a configured test command that fails on the change runs
again, whole, on a clean checkout of `base_sha`, and red there too is `inconclusive`. In a suite
that was already red this hides every test the change breaks.

97478d6 tried to fix that by running each failing test alone on the base. An adversarial review
found 25 ways a test run alone disagrees with the same test inside the base suite: order
dependence, conftest collection, `sys.path` set up by other tests, `xfail`, `-x` and `-r` flags
in the configured command, git-ignored files and shell quoting among them. The narrow run could
hide a test the change broke, and it could blame a test that was red on the base. Its claim that it
saved time is withdrawn with it.

## Rule

Only the `test` key changes, and only when the base run exits 1. Lint, and any other exit code,
keep the whole-command comparison.

1. **The base runs once, whole**, exactly as in 7a945e4. No narrowed command is built, so no test
   name read from output reaches a shell. The cost is the same as 7a945e4.
2. **Both outputs are read one failing test at a time.**
   - pytest: the `FAILED` and `ERROR` lines of the last short test summary. The summary counts
     only if its lines match the tally in pytest's last line, and a summary header that a test
     printed earlier is not the summary. A file that fails to collect is one unit.
   - `go test` in package list mode: each `--- FAIL: TestX` inside the block that ends
     `FAIL\t<package>`, or a bare package whose build or setup failed. The module path comes
     from `go.mod`.
3. **A unit that fails on the change is a regression only on positive evidence.** All of these
   must hold:
   - the base run reached its end;
   - the base run does not explain it: it is not among the base's failing units, its file did not
     fail to collect there, and no other case of the same parametrised test fails there (cases are
     compared without their ids);
   - its file is in the change's tree (`git ls-files --cached --others --exclude-standard`), so a
     git-ignored file is never blamed;
   - for Go, the test is declared in one of the change's `_test.go` files.

   A regression is `fail`, named in the detail with one of three phrases: "passes on the base,
   fails on the change", "fails on the change and is not on the base", or "builds on the base,
   fails to build on the change".
4. **A base run that stopped early explains nothing and blames nothing.**
   - pytest: a `!!!` line (`-x`, `--maxfail`, an interrupted run).
   - Go: a panic or `fatal error` line, `-failfast`, or a FAIL block whose last line before
     `FAIL\t<package>` (coverage lines aside) is not a bare `PASS` or `FAIL`. Probes on
     golang:1.22-alpine showed that a binary which reaches its end prints that bare line, and one
     that calls `os.Exit` or `log.Fatal` mid-run does not.
5. **Everything else keeps the whole-command comparison**: `inconclusive` when the base is red.
   That covers output these readers cannot place, a runner other than pytest or `go test` run
   directly, shell syntax in the command, and every failing unit the base run explains.

## What it does not change

- A pass still needs a discriminating frozen example, reproduction commit or change test.
- The change test and lint work as before, and a change-side timeout is still `error`.
- The base checkout still has no git-ignored files.

## Stricter, and the limits that remain

**Stricter than 7a945e4.** A test the change breaks in a suite that was already red was
`inconclusive`; it is now `fail`. So is a failing test the change adds, and a red test the change
renames (its new id is not on the base; `tests/test_verify_units.py` pins this).

**Known limits.** None of these has been observed in a run.

- **Flaky tests.** A test that fails by chance on the change and passed in the base run is blamed.
  Only a single run on each side is compared.
- **A dirty project directory.** The change runs in the project directory. An untracked,
  not-ignored file there counts as part of the change, and a failure it causes is blamed on the
  change.
- **"Not on the base" wording.** A renamed test, or a test a new subclass inherits, reads "fails on
  the change and is not on the base" even when the same body was red on the base under another
  id.
- **A forged Go marker.** A Go test that prints a bare `FAIL` line and then exits makes a stopped
  run read as finished.
- **Conservative misses.** A base run that stopped early, or any failing case of a parametrised
  test on the base, hides a real regression in the rest of that run or that test. The verdict is
  `inconclusive`, as under 7a945e4.

## Evidence on the lab branch

**Frozen examples.** Ticket `per-test-whole-base` has seven examples, run on three kernels (pytest
9.1.1):

| kernel | accepts (3) | rejects (4) |
|---|---|---|
| 7a945e4, whole-command rule | 3 pass | 4 fail: each regression reads "fails on the base too" |
| 2082eb1, narrow runs (97478d6 plus f74bddb) | 3 fail: each blames a test the base explains | 4 fail: each regression is hidden |
| 83a6e18, this rule | 3 pass | 4 pass |

**Unit tests.** `tests/test_failing_units.py` has 28 tests on pytest and Go output captured from
probes. `tests/test_verify_units.py` has 4 verify-level tests: a failure seen only in the whole
suite, parametrised ids holding a space and a `$`, a renamed red test, and the exit-code and key
guard.

**Mutation pass.** Each guard was deleted in turn. Ten mutants survived the suite and the seven
examples. Eight of those guards now have a test, and two guards were removed as redundant. The Go
module-path check is kept for readability, although the declared-in-change check makes it
redundant.

**Go end to end** on 83a6e18, in a golang:1.22-alpine container with the branch mounted
read-only:

| scenario | verdict | detail |
|---|---|---|
| new test file, right change | pass | |
| change test that passes on the base too | fail | it does not discriminate |
| test added, code unchanged | fail | "not on the base: TestNew" |
| red base, change breaks a passing test | fail | "passes on the base: TestGuard" (7a945e4 gives pass) |
| red base, clean change | inconclusive | |
| base exits early, before the broken test | inconclusive | the conservative reading |
| `-failfast` on a red base | inconclusive | |

**check.sh** passed. `factory verify` parked at tier high and was not self-approved.

## Owner decisions

1. Accept the per-test judgment against the whole base run in AD-9, including the new `fail` for a
   test the change broke in a suite that was already red.
2. Renames: accept "not on the base" as a `fail` for a red test the change renames, or treat a red
   base as covering it.
3. Accept the known limits above, or ask for a second change-side run before blaming (flaky
   tests), at the cost of one more suite run on the fail path.
4. Before the merge into the lab branch: count false blames from a null change on two or three
   real repositories with red suites. The count goes here.
