---
kind: feature
---

When the configured test command runs `go test`, the change test for a changed `_test.go` file
runs only the test functions that file declares (`func TestX`, `ExampleX`, `FuzzX`, not
`TestMain`), with `go test -count=1 -run '^(TestA|TestB)$' ./<package>`. Changed files in the
same package share one command. A changed `_test.go` file that declares no test function, or
cannot be read, keeps today's whole-package command for its package. The same scoping applies to
a bug ticket's reproduction commit, reading the files at that commit. Before this, the change
test ran the whole package on both sides, so a test already red in the package failed a right
change, and also made a change test that passes on the base look like discrimination.

lane: full
