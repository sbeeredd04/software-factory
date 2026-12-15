# Fast-lane example

Before the first code edit when the ask names behaviour. After `factory freeze` writes
`examples.lock` nobody can edit it; verify runs it on the base and on the change.

- `.factory/tickets/<id>/examples/accept-<name>.<ext>`: the named behaviour in the project's
  test style, failing on the current code.
- `reject-<name>.<ext>` only for an input this change starts refusing (an existing refusal
  does not count); else `NO_REJECT.md`, one sentence why. Freeze needs one of the two.
- Line 1, alone after the comment marker: the run command, as `factory config get
  checks.test` writes it: `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`,
  `// run: go test ./internal/config/`.
- Runners that find tests only in the package tree (Go, jest): line 2 `// at: <path in the
  repository>` where no file exists; verify copies it there and removes it. Never copy it.
- The real extension (`_test.go`, `.test.tsx`), never `.txt`: verify fails a file it cannot
  run, and a frozen file cannot be fixed.

Then run each case and see it fail (one that passes tests nothing: rewrite it, or swap a
reject case for `NO_REJECT.md`), `factory freeze <id>`, never touch the examples again, and
make the change.
