# Fast-lane example

Written before the code. Once `factory freeze` writes `examples.lock` it can never be edited;
verify runs it on the base and the change.

- `.factory/tickets/<id>/examples/accept-<name>.<ext>`: the named behaviour in the project's
  test style. Plus `reject-<name>.<ext>` only for an input this change starts refusing; else
  `NO_REJECT.md`, one sentence why.
- Line 1, alone after the comment marker, the run command as `factory config get checks.test`
  writes it: `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`.
- Runners that find tests only in the package tree (Go, jest): line 2 `// at: <path in the
  repository>` where no file exists; verify copies it there. Never copy it yourself.
- The real extension (`_test.go`, `.test.tsx`), never `.txt`: a frozen file that cannot run
  fails and cannot be fixed.

Run each case and see it fail (one that passes tests nothing: rewrite it, or swap a reject
case for `NO_REJECT.md`), then `factory freeze <id>`.
