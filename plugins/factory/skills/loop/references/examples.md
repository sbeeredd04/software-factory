# Fast-lane example

Read this before the first code edit when the ask names behaviour. One frozen example,
written before the code, is the check the code cannot bend: once `factory freeze` writes
`examples.lock`, nobody can edit it, and verify runs it on the base and on the change.

## Write

- `.factory/tickets/<id>/examples/accept-<name>.<ext>`: the behaviour the ask names, in the
  project's own test style. It must fail on the current code.
- A `reject-<name>.<ext>` case only for an input this change starts refusing. Like the accept
  case it must fail on the current code and pass after the change, or verify fails it as
  `does not discriminate`. A refusal the code already has is not a reject case. When the change
  adds no refusal, write `NO_REJECT.md` with one sentence on why. Freeze needs one of the two.
- First line: the command that runs it, with the language's comment marker and nothing else
  on the line: `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`,
  `// run: go test ./internal/config/`, `-- run: ...`. Use the configured test command
  (`factory config get checks.test`) as it is written.
- Go, jest and other runners that only find tests inside the package tree: add a second line
  `// at: <path in the repository>` where no file exists. Verify copies the frozen file there
  and removes it after. Do not copy it yourself.
- Use the real extension (`_test.go`, `.test.tsx`), never `.txt`. Verify fails an `accept-`
  or `reject-` file it cannot run, and a frozen file cannot be fixed later.

## Then

1. Run every `accept-` and `reject-` case with its run line and see each fail. If one passes,
   it tests nothing and verify will fail it: rewrite it, or drop a reject case for `NO_REJECT.md`.
2. `factory freeze <id>`. Do not touch the examples after this.
3. Make the change. The example is evidence; a change test of your own is still welcome.
