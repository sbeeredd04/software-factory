# Verify

Goal: an independent verdict. You built the change, so you do not grade it.

## 1. Dispatch the verifier and the reviewer

Start two subagents with the Agent tool, in parallel, in one message. Each runs in a fresh
context and cannot write files.

- `factory:verifier`: give it the ticket id, the branch and the `base_sha` from
  `factory run show <id>`, and the project root. It returns
  `{"verdict": "pass|fail|flaky|environment|mismatch", "evidence": [...]}`.
- `factory:reviewer`: give it the ticket id, the branch, the `base_sha` and the `tier`
  from the same record. It returns `{"findings": [{"kind", "file", "line", "detail",
  "blocking"}]}`.

Do not pass either one your plan, your reasoning or your own test results; that would
bias it.

If a reply is not its shape, dispatch that agent once more. A verifier that fails again
counts as `environment` with the reply as evidence. A reviewer that fails again makes the
verdict `environment`, with one evidence item `{"check": "review:error", "command": "",
"result": "error", "detail": "reviewer reply was not valid JSON"}`, so a broken review
parks the run instead of passing silently.

## 2. Combine and write the evidence file

Start from the verifier's verdict and its `evidence` list.

- Add one evidence item per blocking finding, whatever the verdict, so one retry fixes
  both:
  `{"check": "review:<kind>", "command": "", "result": "fail", "detail": "<file>:<line> <detail>"}`.
- Verdict `pass` and any blocking finding: the verdict becomes `fail`.
- Otherwise keep the verifier's verdict. Non-blocking findings go in the report only.

`factory run verdict` reads a file that holds a JSON list. Write only the combined
evidence array with the Write tool to a file outside the repository's tracked paths and
outside `.factory/`, for example `<temp dir>/factory-<id>-evidence.json`. Use that one
path per ticket and overwrite it for each verdict.

## 3. Record the verdict

`factory run verdict <id> --session <session> --verdict <verdict> --evidence-file <file>`

The kernel applies the budget (SPINE AD-8). Read the returned `phase`:

| Verdict | Phase returned | Next |
| --- | --- | --- |
| `pass` | `integrate` | `integrate.md` |
| `fail`, budget left | `build` | `build.md`; attempts went up by one |
| `fail`, budget spent | `parked` | the kernel set the question; report it |
| `environment` | `parked` | the kernel set the question; report it |
| `mismatch` | `parked` | the kernel set the question; report it |
| `flaky` | `verify` | a `rerun` event was logged; see below |

## 4. Flaky

A flaky verdict means a check failed, then passed on a re-run, with nothing else wrong.
Re-dispatch only the verifier; keep the reviewer's findings from this attempt.

Count the `rerun` events in the record's history (`factory run show <id>`) since the
last `advanced` event into `verify`. Do not count from memory.

- No earlier `rerun` in this attempt: dispatch the verifier again, fresh, combine its
  new verdict with the reviewer's findings as in step 2, and record it.
- One earlier `rerun` in this attempt: do not loop. Record it as `environment`, adding one
  evidence item `{"check": "loop", "result": "flaky_twice", "detail": "<the check>"}`, so
  the run parks and the developer sees the unstable check.

## 5. After a park

Report the question from the record with your recommendation (see `escalate.md` and
`report.md`), then release your claim. When the developer answers, ground resumes the run.
For a spent budget, "retry" means a new budget: ground passes `--max-attempts` with the
answer (`ground.md`, step 6).
