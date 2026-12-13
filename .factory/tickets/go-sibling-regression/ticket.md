---
kind: feature
---

A Go test the change breaks is caught even when another package fails without naming a test, and
even when the configured command is one the per-test reader cannot read. When a configured `go test`
run is red on both sides, a package that fails on the change without naming a test (a test binary
that exits early through log.Fatal or os.Exit, a TestMain that exits, a panic outside a test) is now
its own unit, `package::`, instead of making the whole run unreadable. It is blamed, as "passes on
the base, fails on the change", only when the base run of that package ended `ok`, listed at least
one passing test, and listed no skipped or failed one. Otherwise it is not blamed, and the other
failing units are still judged one at a time. The change test is narrowed to the functions a changed
`_test.go` file declares only when the configured command is one failing_units reads (`go test` run
directly, with no shell syntax). For any other `go test` command the package runs whole, as before
go-change-test-scope, because the configured check then cannot judge the package's other tests.
Before this, a hunt over 83a6e18 confirmed two right-looking verdicts of pass on real regressions of
an unchanged sibling test: in both, another package that named no test made the configured check
inconclusive, and the narrowed change test did not run the sibling.

lane: full
