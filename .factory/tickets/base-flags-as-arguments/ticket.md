---
kind: feature
---

The base run's pass-listing flag no longer reaches the processes a test starts, no longer replaces
the user's go env settings, and no longer breaks a pytest command that disables the terminal
plugin. Since base-pass-evidence, a configured test that fails on the change runs again on base_sha
with `PYTEST_ADDOPTS=-rfEp` or `GOFLAGS=-v` in its environment, so the base run lists each pass. A
hunt over f41253d confirmed three harms of the environment variable: a test that runs pytest or
`go run` and checks the output is red on the base only, so a real regression in it reads "fails on
the base too"; it overrides a `go env -w GOFLAGS` setting, so the base builds other tags; and
`pytest -p no:terminal` rejects `-rfEp` and exits 4. Now the flag goes on the base command line,
right after the runner (`go test -v ...`, `... pytest -rfEp ...`), where only that runner reads it.
A flagged base run that exits with anything but 0 or 1 runs again as configured, and that run is the
base. A Go package that names no failing test is a clean pass on the base only when every test that
started (`=== RUN`) printed its own result line, so a result glued to a test's output is never read
as a pass.

lane: full
