# Proposal: the Go change test runs only the tests it declares (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in f74bddb, limited in
f41253d to commands the per-test reader recognises, and guarded in 29ac393 by a whole-package run
on the change (see the amendments below). It amends
the change-test rule in [ad9-change-tests.md](ad9-change-tests.md). SPINE is not edited until
the owner accepts.

## Problem

When `checks.test` runs `go test`, the change test for a changed `_test.go` file ran
`go test -count=1 ./<package>`. That is the whole package, on the base with the changed files
overlaid and on the change. A test already red in that package decides both sides:

- **A right change fails.** The change side exits 1 on the old red test, so `change-test` is
  `fail` and so is the verdict. Frozen example
  `accept-a-go-change-test-runs-only-its-own-tests.py` shows it on 8697e62.
- **Discrimination is misread.** The base side exits 1 on the old red test, so a new test that
  passes on the base too reads as failing there. Frozen example
  `reject-a-go-change-test-passing-on-the-base-is-not-discrimination.py` shows it on 8697e62.

Found while testing the per-test base comparison ([ad9-per-test-base.md](ad9-per-test-base.md)):
in its all-red container scenario the configured test came back `inconclusive` as designed,
and the verdict still failed on the change test.

## Rule

- **Scoping:** for each package with changed `_test.go` files, the change test runs
  `go test -count=1 -run '^(A|B)$' ./<package>`. The names are the top-level `Test`,
  `Example` and `Fuzz` functions those files declare (`TestMain` left out). They are read
  from the change's working tree, or, for a bug ticket's reproduction commit, from that commit.
- **Fallback:** a package runs whole, as before, when one of its changed files declares no
  test function or cannot be read.
- **Selection:** `-run` selects tests, examples and fuzz seed runs
  (`go help testflag`). Subtests of a selected test run, because `'^(A|B)$'` constrains only
  the top level.

## What it does not change

- **The judgment:** fails on the base and passes on the change is `pass`; fails on the change
  is `fail`; passes on both is `skipped`.
- **pytest:** change tests still name the file, so a red test in the same file still decides
  them.
- **The per-file limit holds for Go too.** A changed file that also holds the old red test
  runs it. The container scenario that edits `legacy_test.go` comes back `fail`, as before.

## Looser and stricter

**Looser:** a right change in a package with a red test can now pass. That is the purpose. The
red test still shows in the configured test, `inconclusive` or named there.

**Stricter:** a new test that passes on the base, in a package with a red test, now reads
`skipped`. It used to count as discrimination. With nothing else that discriminates, verify
fails with `discriminate`.

## Evidence on the lab branch

- **Frozen examples:** ticket `go-change-test-scope` has two. Both fail on 8697e62 for the
  stated reason (the change test ran the whole package and `TestLegacy` failed it) and pass
  on f74bddb. They run against a stand-in `go` on PATH that prints Go's package-list format,
  because the host has no Go.
- **Unit tests:** `tests/test_go_change_scope.py` has 4 tests: one package from two files,
  `TestMain` left out, a file with no test function, and no tree or a missing file.
- **Real Go:** in a golang:1.22-alpine container, with the branch mounted read-only:

  | scenario | change test | verdict |
  |---|---|---|
  | new test file next to a red test | `pass` (base exit 1, change exit 0) | `pass` |
  | new test that passes on the base | `skipped` | `fail` (discriminate) |
  | new test added to the file holding the red test | `fail` | `fail` |
  | wrong change, new test with a subtest | `fail`, naming `TestNew/sub` | `fail` |

- **Checks:** `bash scripts/check.sh` passed on f74bddb.
- **The factory's own gate:** `factory verify` parked before the checks at tier high, on the
  two untracked setup files and 292 lines in 6 files. Not self-approved.

## Seen on the way

The per-test reader marks a Go test `absent` only when its package passed. In the wrong-change
scenario the new failing test shares a package with the red one, so its base state is `unknown`
and the configured test falls back to the whole command, `inconclusive`. The change test
still fails that change, so no verdict is lost. Reading `=== RUN` lines under `-v` would place
it.

## Amendment after the hunt (f41253d)

The hunt over 83a6e18 found the price of scoping (its findings 6 and 20). A change that broke an
unchanged sibling test in the same package passed verify. The narrowed change test never ran the
sibling, and the configured test could not name it: another package failed without naming a
test, the Go reader gave up on the whole run, and the configured test fell back to
`inconclusive`.

f41253d narrowed only when the configured command is one the per-test reader recognises
(`failing_units.runner`: no shell metacharacters, first tokens `go test`). It counted on the
configured test to name a sibling the change breaks, with a package that fails without naming a
test as its own unit, `package::`
([ad9-per-test-whole-base.md](ad9-per-test-whole-base.md)). Any other `go test` command ran each
changed package whole, as before f74bddb. The second hunt showed that the configured test cannot
be counted on for this, and 29ac393 replaces the guard (next section).

**The limit, by mechanism.** A whole-package change test is judged by exit code, so a sibling
test red on both sides fails it, and the verdict with it, though an oracle finds no regression.
That happens:

- on f41253d, when the configured command is not recognised, such as `go test ./... 2>&1`. A
  probe with one red sibling: 83a6e18 and a9eda4c pass, f41253d and 7a945e4 fail;
- on every kernel, when a changed `_test.go` declares no test function (a helper file);
- on every kernel, when a `TestMain` gates the package, since `-run` does not get past it.

The bench configures plain `go test ./...`, which is recognised; with it the same probe passes on
f41253d. 29ac393 removes the first case; the other two remain.

**Not built.** Judge the kernel's own whole-package command test by test against a clean base.
The reader can read `go test -count=1 ./<package>` whatever the configured command looks like, so
a sibling red on both sides would be explained and a sibling the change breaks would be named.
29ac393 builds a coarser form: it compares the whole-package run by exit code on each side.

## Amendment after the second hunt (29ac393)

The second hunt, over f41253d, confirmed nine more breaks of the narrowed change test (ticket
`go-narrowed-change-test-guard`). Seven are regressions of an unchanged sibling test that passed
verify, because the configured test could not name the sibling:

- the sibling ends the test binary (`os.Exit`, `log.Fatal`, a panic in a goroutine) in a package
  that also has a skipped test;
- a `--- FAIL` or `--- PASS` line is glued to output a test printed without a trailing newline;
- a `go.work` workspace whose package paths the reader cannot place;
- a test declared on an indented `func` line;
- narrowing decided by the first configured command while a second one, which the reader cannot
  read, covers the package.

The other two are false blames: a narrowed test that needs an earlier test in its package fails
when run alone, on both sides, and that failed a clean change.

**Rule.**

- The narrowed run, `go test -count=1 -run '^(A|B)$' ./<package>` on the overlaid base and on the
  change, still decides discrimination.
- The package also runs whole on the change, `go test -count=1 ./<package>`. Only exit codes are
  compared, so no output has to be read.
- Narrowed run green and whole package green: the narrowed result stands.
- Narrowed run green and whole package red: the package runs whole on a clean checkout of the base,
  made only then. Green there, or no such package there, is `fail` ("passes on the base, fails on
  the change, run whole", or "fails on the change, run whole, and is not on the base"). Red there
  too, the narrowed result stands.
- Narrowed run red on the change and whole package green: the narrowed test needs an earlier one,
  so the package is judged whole on both sides, as before f74bddb.
- A whole run that times out is `error`, as for any change test.
- Every `go test` command narrows again: the guard no longer reads the configured command's
  output. A bug ticket's reproduction commit is judged the same way.

**Cost.** One more `go test -count=1` run of each narrowed package on the change. A clean base
checkout and one more package run only when the whole package fails on the change.

**Evidence.**

- **Frozen examples:** three, each failing on f41253d for the stated reason and passing on 29ac393:
  a sibling regression beside a skipped test fails the change test; a red sibling does not fail a
  right change under a command the reader cannot read; a new test that needs an earlier test is
  judged with its package. The five Go examples of `go-change-test-scope` and
  `go-sibling-regression` still pass.
- **Unit tests:** `tests/test_go_change_scope.py` has 12 tests, 6 of them new: the decision table
  of the guard, the whole-package command and narrowing under any `go test` command.
- **Real Go.** Every hunt scenario and its refuter copies, 78 in Go, replayed in a
  golang:1.22-alpine container. On the final kernel (105d83f, which leaves the change test as
  29ac393 has it), 35 differ from f41253d in the change test:

  | change from f41253d | scenarios |
  |---|---|
  | sibling regression now fails the change test, as on 7a945e4 | 21 |
  | hanging sibling: the whole run times out, verdict `environment` instead of `pass` | 2 |
  | false blame gone: an order-dependent narrowed test (2), a red sibling under a command the reader cannot read (1) | 3 |
  | evidence only, verdict already right on f41253d | 8 |
  | evidence only, verdict still wrong (a `TestMain` gates the package; limit below) | 1 |

**Limits that remain.**

- A changed `_test.go` file that declares no test function, or a `TestMain` that gates the
  package, still runs the package whole and is judged by exit code. A sibling red on both sides
  then fails a right change, on every kernel. Probes `sib-red-helper` and `sib-red-pkg`.
- A sibling that hangs makes the whole run time out. The change is held as `environment`, but the
  sibling is not named.
- A sibling red on the base that the change breaks in another way is not blamed: red on the clean
  base keeps the narrowed result.
- A flaky sibling that fails on the change and passes on the clean base is blamed. Each side runs
  once.
- A Go analyzer fixture under `testdata/` named `*_test.go` counts as a changed test file and
  fails its change test, on every kernel. One of two skeptics refuted this claim; it is recorded,
  not fixed.

## Owner decisions

1. Accept the scoping for Go change tests and reproduction commits.
2. Whether pytest change tests should be narrowed to changed functions too. That would need the
   diff's function names, which the kernel does not read today.
3. Accept the 29ac393 guard, at one more package run on the change per narrowed package, with the
   limits above. It replaces the f41253d guard. The per-test judgment of the whole-package run
   (not built) would also explain a sibling red on both sides.
