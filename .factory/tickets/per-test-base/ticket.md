---
kind: feature
---

A configured test command that fails on the change is judged one failing test at a time. Verify
reads the failing tests from the runner's output (pytest `FAILED` and `ERROR` summary lines; in
`go test` output, `--- FAIL: TestX` inside a failing package, or a package whose build failed)
and runs only those on a clean checkout of base_sha. A test that passes there, or does not exist
there, and fails again when run alone on the change is a regression: `fail`, named in the detail.
When every failing test also fails on the base, the result is `inconclusive`, as before, and the
whole suite does not run on the base. Output that cannot be read, a runner other than pytest or
`go test`, more than 50 failing tests, a test whose state on the base is unknown, or a regression
that does not repeat when run alone falls back to running the whole command on the base. The
evidence command stays the configured command. Before this, a suite already red on the base made
the comparison inconclusive, which also hid every test the change broke.

lane: full
