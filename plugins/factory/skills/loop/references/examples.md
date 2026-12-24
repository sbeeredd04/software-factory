# Fast-lane example

Written before the code. Once `factory freeze` writes `examples.lock` and the code has changed, it
can never be edited; verify runs it on the base and the change.

- `.factory/tickets/<id>/examples/accept-<name>.<ext>`: the named behaviour in the project's
  test style. Plus `reject-<name>.<ext>` only for an input this change starts refusing; else
  `NO_REJECT.md`, one sentence why.
- Line 1, alone after the comment marker, the run command as `factory config get checks.test`
  writes it: `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`.
- Runners that find tests only in the package tree (Go, jest): line 2 `// at: <path in the
  repository>` where no file exists; verify copies it there. Never copy it yourself.
- The real extension (`_test.go`, `.test.tsx`), never `.txt`.

Then `factory freeze <id>`. It runs each case once without the change and locks nothing
(`unusable_example`) while one cannot run or passes already: rewrite that one, or swap a reject
case for `NO_REJECT.md`. Read `fails_today`: each must fail for the missing behaviour. One
that fails for a slip of its own: `factory freeze <id> --undo`, correct it, freeze again, all before the
first change to the code.
