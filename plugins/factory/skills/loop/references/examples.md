# Fast-lane example

If this run has already frozen examples, reuse them and return to the current
step. Stop on a missing or mismatched lock from a prior freeze. For a rename,
docs or refactor keep the existing verification path. Write the following only
for a new fast behaviour change, before changing code.

If another feature consumes this result later, carry the example through that use.
Choose the last observable consequence of the requested rule. Check an unaffected
case as well, within that trace or in the normal suite if it already passes.
The map guides this search. A missing edge leaves a question to investigate.

- `.factory/tickets/<id>/examples/accept-<name>.<ext>`: the named behaviour in the project's
  test style. Plus `reject-<name>.<ext>` only for an input this change starts refusing; else
  `NO_REJECT.md`, one sentence why.
- Line 1, alone after the comment marker, the run command as `factory config get checks.test`
  writes it: `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`.
- Runners that find tests only in the package tree (Go, jest): line 2 `// at: <path in the
  repository>` where no file exists; verify copies it there. Never copy it yourself.
- For Python unittest, use `# run: python3 -m unittest test_example.py` and
  `# at: test_example.py` on line two with an unused module name. A direct
  `.factory/` path can fail to import before a single assertion runs.
- The real extension (`_test.go`, `.test.tsx`), never `.txt`.

On a fresh ticket with a clean project, run `factory freeze <id> --before-build`
as its own step. Wait for the result before writing the change. Inspect the
baseline commit, lock and failure. A `baseline_changed` result means the early
snapshot is unavailable. Preserve all existing work. If the change is already
underway or the project has unrelated edits, run `factory freeze <id>` for
the usual baseline comparison and report the missing early evidence.
On `unusable_example` inspect why it failed.
Correct a broken example. Use `NO_REJECT.md` only when there is no new refusal.
Check in `fails_today` that each case fails for the missing behaviour. For a slip
in a newly locked draft before any code change, approval or verdict, use
`factory freeze <id> --undo` to correct it and freeze again. Respect a refusal.
