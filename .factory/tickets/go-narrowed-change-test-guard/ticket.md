---
kind: feature
---

A narrowed Go change test no longer hides a sibling test the change breaks, and no longer fails a
right change whose new test needs an earlier test in its package. Since go-change-test-scope, the
change test for a package with changed `_test.go` files runs only the test functions those files
declare. go-sibling-regression narrowed it only for commands the per-test reader recognises and
trusted the configured test check to judge the package's other tests. A hunt over f41253d confirmed
cases where that trust failed (a skipped test in the package, a go.work layout, a second configured
command, output glued to a `--- PASS` line, an indented declaration) and cases where the narrowed
run was itself wrong (a test that needs an earlier test's setup). Now exit codes decide, whatever the
configured command: each narrowed package also runs whole on the change. Green there, the narrowed
result stands, unless the narrowed run fails alone; then the package is judged whole on both sides,
as before go-change-test-scope. Red there, the package runs whole on a clean checkout of base_sha,
without the changed test files. Green on that clean base, or missing from it, is `fail`; red there
too, the narrowed result stands, so a test already red in the package still does not fail a right
change. The same check applies to a bug ticket's reproduction commit.

lane: full
