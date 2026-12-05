# Proposal: the Go change test runs only the tests it declares (SPINE AD-9)

Status: proposed 2026-12-05 for the owner; implemented on the lab branch in f74bddb. It amends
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

## Owner decisions

1. Accept the scoping for Go change tests and reproduction commits.
2. Whether pytest change tests should be narrowed to changed functions too. That would need the
   diff's function names, which the kernel does not read today.
