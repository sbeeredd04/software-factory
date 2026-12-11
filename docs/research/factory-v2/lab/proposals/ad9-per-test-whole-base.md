# Proposal: a red configured test judged against the whole base run (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in 9d051f8, f9a04c2 and
83a6e18, then corrected after a hunt in a9eda4c (ticket `base-pass-evidence`) and f41253d
(ticket `go-sibling-regression`), and after a second hunt in 105d83f (ticket
`base-flags-as-arguments`). It supersedes [ad9-per-test-base.md](ad9-per-test-base.md) (97478d6) and extends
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

Only the `test` key changes. Its base run carries a pass-listing flag (rule 3) whatever it exits
with; the per-test reading applies only when that run exits 1. Lint, and any other base exit code,
keep the whole-command comparison.

1. **The base runs once, whole**, exactly as in 7a945e4. No narrowed command is built, so no test
   name read from output reaches a shell. The cost is the same as 7a945e4.
2. **Both outputs are read one failing test at a time.**
   - pytest: the `FAILED` and `ERROR` lines of the last short test summary. The summary counts
     only if its lines match the tally in pytest's last line, and a summary header that a test
     printed earlier is not the summary. A file that fails to collect is one unit.
   - `go test` in package list mode: each `--- FAIL: TestX` inside the block that ends
     `FAIL\t<package>`, or a bare package whose build or setup failed. A package that fails
     without naming a test (a `TestMain` that exits, a `log.Fatal`) is the unit `package::`. The
     module path comes from `go.mod`.
3. **A unit that fails on the change is a regression only on positive evidence.** All of these
   must hold:
   - the base run reached its end;
   - for "passes on the base", the base output lists it as a pass. The base command carries the
     runner's own flag on its command line, right after the runner: `-rfEp` after `pytest`, `-v`
     after `go test`. Only a test named on a `PASSED` or `--- PASS` line counts. A flagged base
     run that exits with anything but 0 or 1 (`-p no:terminal` makes pytest refuse `-r`) runs
     again as configured, and that run is the base. A test the base skipped, deselected, xfailed,
     never collected or never reached is not a pass. A `package::` unit counts only when its base
     block ended `ok`, listed passes and nothing else, and every test it started (`=== RUN`)
     printed its own result line;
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
- Lint works as before, and a change-side timeout is still `error`. The change side of the test
  check runs exactly as before; only the base side gains the flag in rule 3.
- The change test works as before, except that a Go change test is narrowed to the changed test
  functions and backed by a whole-package run on the change
  ([ad9-go-change-test-scope.md](ad9-go-change-test-scope.md)).
- The base checkout still has no git-ignored files.

## Stricter, and the limits that remain

**Stricter than 7a945e4.** A test the change breaks in a suite that was already red was
`inconclusive`; it is now `fail`. So is a failing test the change adds, and a red test the change
renames (its new id is not on the base; `tests/test_verify_units.py` pins this).

**Known limits.** None has been seen in a bench run. The acceptance round below built the first
two on purpose and both blamed a test that is no regression; both did the same on 83a6e18.

- **Flaky tests.** A test that fails by chance on the change and passed in the base run is blamed.
  Only a single run on each side is compared.
- **A dirty project directory.** The change runs in the project directory and the base in a
  clean checkout. An untracked, not-ignored file there counts as part of the change, and a failure
  it causes is blamed on the change. A git-ignored file is not in the tree, but a test that reads
  one still sees it on the change side only: a leftover the developer, or an earlier run, left in
  the project directory can make a test fail there and pass on the base.
- **"Not on the base" wording.** A renamed test, or a test a new subclass inherits, reads "fails on
  the change and is not on the base" even when the same body was red on the base under another
  id.
- **A forged Go marker.** A Go test that prints a bare `FAIL` line and then exits makes a stopped
  run read as finished.
- **Conservative misses.** A base run that stopped early, or any failing case of a parametrised
  test on the base, hides a real regression in the rest of that run or that test. So does a test
  the base xfailed, skipped or never collected when the base is red: there is no listed pass, so
  the verdict is `inconclusive`, as under 7a945e4. On a green base these still fail.

## Evidence on the lab branch

**Frozen examples.** Ticket `per-test-whole-base` has seven examples, run on three kernels (pytest
9.1.1):

| kernel | accepts (3) | rejects (4) |
|---|---|---|
| 7a945e4, whole-command rule | 3 pass | 4 fail: each regression reads "fails on the base too" |
| 2082eb1, narrow runs (97478d6 plus f74bddb) | 3 fail: each blames a test that is no regression (a git-ignored file, a test red in both whole runs, shifted parametrised cases) | 4 fail: each regression is hidden |
| 83a6e18, this rule | 3 pass | 4 pass |
| f41253d, with base pass evidence | 3 pass | 2 pass; 2 `inconclusive` (an xfail on the base, a test the base never collects) |

The two rejects that f41253d no longer fails are superseded on purpose by `base-pass-evidence`:
83a6e18 failed them by calling a test that never passed on the base "passes on the base". Its own
four accept examples pass on f41253d, and so do the three Go examples of `go-sibling-regression`
(golang:1.22-alpine).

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

## Hunt and acceptance after 83a6e18

**Hunt.** Four finders reported 21 breaks on 83a6e18 that a refuter could not knock down; three
are the same crash. The main class was a false "passes on the base": the reader took every test it did not see fail on the
base as a pass, including tests the base skipped, deselected, xfailed, never collected or never
reached. Two others were Go regressions of an unchanged sibling test that passed: another package
that failed without naming a test made the Go reader give up, and the narrowed change test never
ran the sibling. A file name that is not UTF-8 crashed verify. a9eda4c fixes the first and the
crash, f41253d the Go pair.

**Acceptance on f41253d.** Each of 40 items (the 25 review findings and 15 hunt scenarios) was
replayed on 7a945e4, 83a6e18 and f41253d and judged by an oracle that runs the command with
`--junitxml` or `go test -json` on fresh exports of both commits. Every item f41253d still got
wrong was re-run by two skeptics; all reproduced.

| outcome | items | what |
|---|---|---|
| right per the oracle | 36 | |
| false blame, known limit | 2 | a git-ignored leftover in the project directory; a flaky test. Same on 83a6e18 |
| conservative miss | 2 | an xfail, and a test never collected, on a red base. Same as 7a945e4 |

No item crashed verify.

**One trade the guard makes.** With a configured command these readers cannot recognise, such as
`go test ./... 2>&1`, the Go change test runs each changed package whole again, as 7a945e4 did. A
sibling test red on both sides then fails it. A probe confirmed this: 83a6e18 and a9eda4c pass, and
f41253d and 7a945e4 fail. The same happens on every kernel when the changed `_test.go` declares no
test function. The bench configures plain `go test ./...`, which is recognised. 29ac393 removes
this trade: every `go test` command narrows again.

**Null change.** flipt c172805, a comment appended and verified: on 83a6e18 three calls, on
f41253d two. Every call read the same three failing units on each side (the redis cache tests
`TestSet`, `TestGet` and `TestDelete`), all explained by the base, and blamed nothing. qutebrowser c09e did not
reach the per-test path (its suite stops without a summary in that image), so there is no pytest
count yet. See [verify-time.md](verify-time.md) for the timings.

## Second hunt and the fixes after f41253d

**Hunt.** Four finders worked on f41253d and two skeptics re-ran each claim. 17 claims survived
both skeptics and 2 were disputed (one skeptic each way). Nine concern the narrowed Go change test;
29ac393 fixes them ([ad9-go-change-test-scope.md](ad9-go-change-test-scope.md)). Eight concern the
base side of this rule:

- The flag lived in `PYTEST_ADDOPTS` or `GOFLAGS`, so every process a test started inherited it. A
  test that runs pytest or `go run` and checks the output was red on the base only, and a
  regression in it read "fails on the base too".
- `GOFLAGS` in the environment replaces a `go env -w GOFLAGS` setting, so the base built other
  tags: a false blame one way, a masked regression the other.
- `-p no:terminal` makes pytest refuse `-rfEp` with a usage error, exit 4, so every regression read
  "fails on the base too".
- A `--- FAIL` or `--- SKIP` line glued to a test's unterminated output, or a nested `go test`
  whose output replaced another package's block, made a red base block read as a clean pass, and
  the package was blamed.
- `-v` sets `testing.Verbose()`, so a test that checks it behaves differently on the base.

**105d83f.** The flag moves onto the command line, right after the runner, so only that runner
reads it. A flagged base run that exits with anything but 0 or 1 runs again as configured. A Go
package that names no failing test is a clean pass on the base only when every test it started
printed its own result line. This fixes all but the last item, which stays a limit (decision 5).
Four frozen examples fail on 29ac393 and pass on 105d83f. `tests/test_failing_units.py` now has 40
tests and `tests/test_verify_units.py` 9.

**Acceptance on 105d83f.** All 116 scenarios of both hunts, refuter copies included, were replayed
on 7a945e4, a9eda4c, f41253d and 105d83f: 78 Go scenarios in golang:1.22-alpine, 38 pytest
scenarios on the host with pytest 9.1.1, and the two with a non-UTF-8 file name in a Linux
container. f41253d was re-run the same way. 65 scenarios give the same result on both kernels. 51
differ: 42 in the verdict, every one toward the oracle and none away from it, and 9 in the
evidence only.

| change from f41253d | scenarios |
|---|---|
| sibling regression caught by the change test (29ac393) | 21 |
| hanging sibling: the change test times out, verdict `environment` instead of `pass` | 2 |
| false blame gone: order-dependent narrowed test (2), red sibling under an unreadable command (1) | 3 |
| pytest regression no longer masked: a test that runs pytest, `-p no:terminal` | 4 |
| Go regression no longer masked: `go env` tags, a test that uses `go run` | 3 |
| false blame gone: glued or forwarded Go output (7), `go env` tags (2) | 9 |
| evidence only, verdict unchanged | 9 |

**Still open after 105d83f.**

- **`testing.Verbose()`** (C3, decision 5): a test gated on it can make a red base read green, so
  the configured test fails a clean change. Same on f41253d.
- **A pass from a package that died later** (disputed): a test with its own `--- PASS` line on the
  base is blamed even when its package died before its summary, which rule 4 says blames nothing.
  Both skeptics' independent oracles found that the blamed test really did regress, so the verdict
  names a real regression; the text of rule 4 or the code should change.
- The whole-package change-test limits listed in
  [ad9-go-change-test-scope.md](ad9-go-change-test-scope.md).

## Owner decisions

1. Accept the per-test judgment against the whole base run in AD-9, including the new `fail` for a
   test the change broke in a suite that was already red.
2. Renames: accept "not on the base" as a `fail` for a red test the change renames, or treat a red
   base as covering it.
3. Accept the known limits above, or ask for a second change-side run before blaming (flaky
   tests), at the cost of one more suite run on the fail path.
4. Before the merge into the lab branch: count false blames from a null change on two or three
   real repositories with red suites. flipt (Go): none in three calls on 83a6e18 and two on
   f41253d. A pytest repository is still to count.
5. Accept the base-only flag in rule 3. Since 105d83f it is on the command line, so no test sees
   it through `PYTEST_ADDOPTS` or `GOFLAGS`. The base run still prints more than the change run,
   and a Go test that reads `testing.Verbose()` sees `true` on the base only (second hunt, C3).
6. Whether to name a test that did not run on the base. With ` -rfEpxs` the base output lists
   xfailed and skipped tests too, so a test xfailed or skipped on a red base that fails on the
   change could be reported with its own phrase ("xfailed on the base, fails on the change")
   instead of `inconclusive`. Not built.
7. A test with its own `--- PASS` line in a base package that died later: blame it, as the code
   does and as the independent oracles support, and say so in rule 4; or blame nothing from a
   stopped package, as rule 4 says today.
