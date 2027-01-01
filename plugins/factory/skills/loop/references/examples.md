# First examples

If this run has already frozen examples, reuse them and return to the current
step. Stop on a missing or mismatched lock from a prior freeze. For a rename,
docs or refactor keep the existing verification path. For a named change on a fresh fast build or initial
full or high plan, submit the first example before editing the product.
After a fast build resumes from a question, test the answer in the project
instead of opening a first draft.

If another feature consumes this result later, carry the example through that use.
Choose the last observable consequence of the requested rule. Check an unaffected
case as well, within that trace or in the normal suite if it already passes.
The map guides this search. A missing edge leaves a question to investigate.

- `accept-<name>.<ext>`: the named behaviour in the project's
  test style. Plus `reject-<name>.<ext>` only for an input this change starts refusing; else
  `NO_REJECT.md`, one sentence why.
- Line 1, alone after the comment marker, the project runner directed at the example.
  Use begin's private `context.tests` or, if missing or settings changed, `factory config get checks.test`.
  For example, `# run: python3 -m pytest .factory/tickets/<id>/examples/accept-x.py`.
- Runners that find tests only in the package tree (Go, jest): line 2 `// at: <path in the
  repository>` where no file exists; verify copies it there. Never copy it yourself.
- For Python unittest, use `# run: python3 -m unittest test_example.py` and
  `# at: test_example.py` on line two with an unused module name. A direct
  `.factory/` path can fail to import before a single assertion runs.
- The real extension (`_test.go`, `.test.tsx`), never `.txt`.

On a clean first fast build or initial full or high plan, pass the complete set
to the kernel with the live session before any approval request. Use a quoted
delimiter. Each key is a flat filename and each value is the file text, with
JSON escapes for newlines and quotes.

```sh
factory ticket draft <id> --session <session> <<'JSON'
{"accept-output.py":"# run: python3 -B check_output.py\n# at: check_output.py\nfrom app import label\nassert label(3) == 'three'\n","NO_REJECT.md":"No new refusal."}
JSON
```

Replace the sample with the project's real behavior. The command stores a
draft only. For an invalid command or placement, correct the set and
resubmit on the same ticket. If edits blocked the first draft, keep them.
There is nothing to freeze. Use the clean starting checkout for required
examples. Otherwise continue the plan with its approvals or verify the fast
change with project tests. Report the missing early snapshot.
On interruption inspect what exists before continuing. Preserve
an existing draft, check its content and stop on disagreement. A missing
or mismatched prior lock needs recovery. Keep edits and permission denials
visible. If the route is unavailable, use authorized intake for new work.

With examples in place on the unchanged project run `factory freeze <id> --before-build`
as its own step. Wait for the result before writing the change. Inspect the
baseline commit, lock and failure. A `baseline_changed` result means the early
snapshot is unavailable. Preserve all existing work. If the change is already
underway or the project has unrelated edits, run `factory freeze <id>` for
the usual baseline comparison and report the missing early evidence.
On `unusable_example` inspect why it failed.
If the entire submitted directory is missing, resubmit only the identical set.
If the first draft needs correction before it can freeze, preserve the evidence,
park the ticket and start fresh authorized intake. Use `NO_REJECT.md` only
when there is no new refusal.
Check in `fails_today` that each case fails for the missing behaviour. For a slip
in a newly locked draft before any code change, approval or verdict, use
`factory freeze <id> --undo` to correct it and freeze again. Respect a refusal.
