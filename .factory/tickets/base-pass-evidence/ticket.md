---
kind: feature
---

A failing test is blamed on the change only on a recorded base pass. When a configured pytest or
`go test` command is red on both sides, verify runs the base side with `-rfEp` appended to
`PYTEST_ADDOPTS` (pytest) or `-v` appended to `GOFLAGS` (go), so that the base output names
the tests that passed there. The change side runs as before, without these. "passes on the base,
fails on the change" then needs the base run to name that very test as passed: an exact
`PASSED <id>` line, with as many `PASSED` lines as the tally's passed count, or a top-level
`--- PASS: TestX` in a Go package where no other line for that test reports a failure or a skip.
A test the base skipped, deselected, xfailed or never reached is not a pass there, and leaves the
whole-command comparison: `inconclusive` when the base is red. "builds on the base" needs a base
package that ran to its end. Two pytest summary headers in one output make it unreadable. A command
that sets its own `-r` or `-v=false` gets no pass evidence and stays inconclusive. A file name
that is not UTF-8 no longer crashes verify. Before this, the base reader treated every test it did
not see fail as a pass: a hunt over 83a6e18 confirmed false blames for tests the base skipped,
deselected, xfailed or never ran, and a crash on non-UTF-8 file names. This supersedes two reject
examples of per-test-whole-base: a test the change breaks while the base xfails it, and a test the
base configuration never collects, are inconclusive now, since neither passed on the base.

lane: full
