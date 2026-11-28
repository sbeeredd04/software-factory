---
name: loop
description: >-
  Drives approved tickets through ground, plan, build, verify, integrate and report,
  keeping every state change in the factory run record, then continues with the next
  workable ticket. Use when factory:start hands over a ticket, or the developer says "run
  the loop on X", "work on ticket X", "resume X", "continue the run", "keep going", "X is
  answered, carry on", "fix CI on X" or "address review comments on X". Not for writing or changing a ticket (use factory:intake).
allowed-tools: >-
  Bash(factory *), Read, Grep, Glob, Write, Edit, Agent, Bash(date -u +%Y%m%dT%H%M%SZ),
  Bash(git status *), Bash(git status), Bash(git diff *), Bash(git diff), Bash(git log *),
  Bash(git show *), Bash(git branch *), Bash(git switch *), Bash(git checkout -b *),
  Bash(git add *), Bash(git commit *), Bash(git fetch *), Bash(git rev-parse *),
  Bash(git push *), Bash(git rebase *), Bash(git restore --staged *), Bash(git ls-remote *),
  Bash(gh pr view *), Bash(gh pr list *), Bash(gh pr checks *), Bash(gh pr create *),
  Bash(gh pr edit *), Bash(gh pr comment *), Bash(gh pr diff *), Bash(gh run view *)
---

# Loop

You take one ticket at a time from grounding to a report, then pick up the next one
with `factory next` until no workable ticket is left. The run record is the state machine
(SPINE AD-8). You change it only with `factory run ...` commands, and every command prints
one JSON object. After each `factory run advance` or `factory run verdict`, read the
`phase` it returns and go to the step for that phase. Do not track attempts or phases in
your head; the record is the truth.

All state lives in the run record and the intent log. After a compaction or in a new
session, resume with `factory next` and ground on the ticket it returns.

## Session id

Use the session id factory:start handed you, unchanged, for every `--session` flag. If you
were invoked directly with none, use `${CLAUDE_SESSION_ID}` when that text was replaced with
an id; otherwise mint one once as `factory-<UTC timestamp>` from
`date -u +%Y%m%dT%H%M%SZ` (for example `factory-20261127T153000Z`) and state it in one line.

## Phase to step

| Phase in the record | Step | Read |
| --- | --- | --- |
| no record, or `ground` | Ground | `references/ground.md` |
| `intake` | Hand the ticket to factory:intake and stop | `references/ground.md` |
| `plan` | Plan | `references/plan.md` |
| `build` | Build | `references/build.md` |
| `verify` | Verify | `references/verify.md` |
| `integrate` | Integrate | `references/integrate.md` |
| `report` | Report | `references/report.md` |
| `parked` | Ground (answered or rejected) | `references/ground.md` |
| `done`, `closed` | Report the outcome, then run `factory next` | `references/report.md` |
| any, ask is "fix CI" or "address review comments" | PR feedback | `references/feedback.md` |

Read a reference only when you reach its step. Each one ends by naming the next command.

## Steps in order

1. **Ground.** Read `factory status`, `factory intent show` and `factory run show <id>`.
   Create the run if there is none, then claim it. Read `references/ground.md`.
2. **Plan.** Scale the plan to the tier from `factory tier <id>`. A high tier parks the
   run with one question; the developer's answer resumes it, and only then does the kernel
   allow plan to build. For a high tier or a new subsystem, fix the invariants first.
   Read `references/plan.md`.
3. **Build.** Work on the run's branch, never the default branch, in small commits. Run
   `factory-design:unslop` on the diff when it is installed. Read `references/build.md`.
4. **Verify.** Dispatch `factory:verifier` and `factory:reviewer` in parallel, fresh,
   combine their results and record one verdict with `factory run verdict --evidence-file`.
   Read `references/verify.md`.
5. **Integrate.** Rebase on the integration branch and open or update the pull request
   with `gh`, or a stack with `factory:stack` when the change is too large for one
   review. A conflict or a moved base sends the run back to ground.
   Read `references/integrate.md`.
6. **Report.** Say what is done, what is next, what is blocked, and the evidence. Record
   one lesson when the run was hard. Read `references/report.md`.
7. **Next ticket.** Run `factory next --session <session>`. A ticket: ground on it.
   `null`: stop and give the final report. Read `references/report.md`, section "Next ticket".

## Escalate only for four reasons

New scope, a conflict with a principle, a mismatch with the intent record, or a real risk.
Everything else inside the approved ticket you decide yourself. When you escalate, ask one
question, give your recommendation and the evidence. Read `references/escalate.md`.

## Rules for every step

- Run one command per Bash call, with no `;`, `&&` or `|`, and read files with Read, never
  `cat`. A compound call runs only when every part is allowed (code.claude.com/docs/en/permissions).
- Every change to `.factory/` goes through a `factory` command. Read files there with
  Read; never write them.
- Never ask the developer to run a command. If a command is denied, read the deny reason,
  change your approach, and if no approach is left, escalate with one question.
- On `lease_expired`, run `factory run claim <id> --session <session>` again to renew,
  then repeat the refused command. On `claimed_by_other`, stop and report; another session
  holds the ticket.
- On `approval_required`, park from plan with one question (`references/plan.md`). On
  `not_frozen`, hand the ticket to factory:intake. On `verdict_required`, leave verify with
  `factory run verdict`.
- On any other refusal (`illegal_transition`, `question_required`, `resume_only`,
  `invalid_answer`, `invalid_evidence`), read its message, fix the call, and retry once.
  If it is refused again, escalate.
- Release your claim with `factory run release <id> --session <session>` when the run
  reaches `done`, `closed` or `parked`, or when you stop.
