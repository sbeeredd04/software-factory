---
kind: feature
---

A configured test command that fails on the change runs once, whole, on a clean checkout of
base_sha, as before. When the base run is red too, the two runs are compared one failing test at
a time. Verify reads the failing tests from both outputs: pytest's short test summary (the
`FAILED` and `ERROR` lines, checked against the counts in pytest's last line), and `go test`
package list output (`--- FAIL: TestX` inside a failing package, or a package whose build
failed). A test that fails on the change is a regression, `fail` and named in the detail, only
when the base run went to the end and does not explain it: it is not among the base's failing
tests, its file did not fail to collect there, no other case of the same parametrised test fails
there, and its file is part of the change's tree (not git-ignored). Every failing test the base
run explains, or any output these readers cannot place, leaves the whole-command comparison:
`inconclusive` when the base is red. A base run stopped early (`-x`, a collection error, a Go
panic or `-failfast`) explains nothing and blames nothing. No narrowed command is built, so no
test name reaches a shell. Before this, a red base suite made the comparison inconclusive and hid
every test the change broke; the narrow-run version (97478d6) judged the base from tests run alone
and turned some fails into passes.

lane: full
