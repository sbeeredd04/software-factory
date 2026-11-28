# Verify

Goal: an independent verdict. You built the change, so you do not grade it.

## 1. Dispatch the verifier

Start the `factory:verifier` subagent with the Agent tool. It runs in a fresh context and
cannot write files. Give it only:

- the ticket id, the branch and the `base_sha` from `factory run show <id>`;
- the project root.

Do not pass your plan, your reasoning or your own test results; that would bias it.

It returns one JSON object: `{"verdict": "pass|fail|flaky|environment|mismatch",
"evidence": [...]}`. If the reply is not that shape, dispatch it once more. If it fails
again, treat the verdict as `environment` with the reply as evidence.

## 2. Write the evidence file

`factory run verdict` reads a file that holds a JSON list. Write only the `evidence`
array, not the whole object, with the Write tool to a file outside the repository's
tracked paths and outside `.factory/`, for example
`<temp dir>/factory-<id>-evidence.json`. Use that one path per ticket and overwrite it
for each verdict.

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

Count the `rerun` events in the record's history (`factory run show <id>`) since the
last `advanced` event into `verify`. Do not count from memory.

- No earlier `rerun` in this attempt: dispatch the verifier again, fresh, and record its
  new verdict.
- One earlier `rerun` in this attempt: do not loop. Record it as `environment`, adding one
  evidence item `{"check": "loop", "result": "flaky_twice", "detail": "<the check>"}`, so
  the run parks and the developer sees the unstable check.

## 5. After a park

Report the question from the record with your recommendation (see `escalate.md` and
`report.md`), then release your claim. When the developer answers, ground resumes the run.
For a spent budget, "retry" means a new budget: ground passes `--max-attempts` with the
answer (`ground.md`, step 6).
