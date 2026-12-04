# Text audit of `plugins/factory` (2026-12-04)

Poteto's classification, applied to the instructions the core plugin ships. No ablation was
run. The next commit deletes only the rows whose action is `delete`. Drop that commit and
this report still stands.

## Classes

- **restates-code.** The kernel, the guard or the CLI already does this, and the sentence
  adds no recovery and no decision. Deleting it does not change what the agent should do.
- **mechanically enforceable.** A hook, an allow rule, a test or a CLI check could force
  it. Today it is only prose, unless the row says the frontmatter or the guard already
  forces it.
- **judgment.** A model has to decide. Keep it.

## Scope

Shipped instructions: the seven `SKILL.md` files, their `references/`, `agents/verifier.md`,
`agents/reviewer.md`, and `references/principles.md`.

Not in scope: `hooks/hooks.json` (already a hook), `evals/` (graders and fixtures, never
run), and the module plugins. Line numbers are from before the deletion commit.

## Deletions the next commit applies

| File | Lines | Class | Why delete |
| --- | --- | --- | --- |
| `skills/start/SKILL.md` | 65–66 | mechanically enforceable | The one-command instruction. Nothing checked it. Agents ignored it on task work. It only split factory calls. Under `bypassPermissions` the permission reason does not apply. Removed from living skills in Phase 1. A Bash call may run a pipeline. The Stop hook is the hook that blocks while background work is still running. |
| `skills/setup/SKILL.md` | 38–39 | mechanically enforceable | Same sentence. |
| `skills/intake/SKILL.md` | 105–106 | mechanically enforceable | Same sentence. |
| `skills/loop/SKILL.md` | 85–86 | mechanically enforceable | Same sentence. |
| `skills/principles/SKILL.md` | 55–56 | mechanically enforceable | Same sentence. |
| `skills/stack/SKILL.md` | 76–77 | mechanically enforceable | Same sentence. |
| `skills/improve/SKILL.md` | 48–49 | mechanically enforceable | Same sentence. |
| `agents/verifier.md` | 19–20 | mechanically enforceable | Same prohibition, plus the exception for the one `cd &&` call in step 3a. Step 3a still says to use that call. The prohibition is what goes. |
| `skills/setup/SKILL.md` | 49–50 | restates-code | "The guard denies writes to kernel-owned files, and `factory repair` does not rewrite corrupt files." The bullet above already says not to hand-fix those files, and the next sentence says to report them. |
| `skills/intake/SKILL.md` | 82 | restates-code | "The kernel refuses to leave intake for plan until this lock verifies." `not_frozen` and the Refusals section already say that, and they say what to do. |
| `skills/loop/SKILL.md` | 23–24 | restates-code | The clause "and every command prints one JSON object." The CLI does that. The rest of the sentence, change state only with `factory run`, stays. |

Nothing else is deleted. Rows marked `phase-1` stay in the text until a hook or a command
exists. Deleting them now would drop a rule that nothing else enforces.

## `skills/start/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–8 | Description: route, and when not to fire | judgment | keep |
| 9 | `allowed-tools` | mechanically enforceable | keep; the frontmatter is the enforcement |
| 14–15 | Route, do not do the work; do not create, claim or advance a run here | judgment | keep |
| 19–20 | Copy the ask word for word | judgment | keep |
| 22–24 | A long or spec-shaped ask is still routed; run doctor before reading project code | judgment | keep |
| 28–31 | One session id, minted once if the platform did not substitute one | judgment | keep |
| 35–36 | Run doctor, then read `references/route.md` | judgment | keep |
| 37–39 | A status ask is answered and stops, even when the project is unhealthy | judgment | keep |
| 40–41 | Unhealthy: setup, then doctor once more, then stop if still unhealthy | judgment | keep |
| 42–44 | An improve ask goes to `factory:improve` and stops | judgment | keep |
| 45–49 | No principle entries: principles once, unless `unattended: true` | judgment | keep |
| 50–51 | Decide whether an approved ticket exists | judgment | keep |
| 52–60 | Route to intake or the loop; hand CI and review asks to the loop | judgment | keep |
| 61 | Report the route in one line | judgment | keep |
| 65–66 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 67–68 | Read factory state through `factory` or by listing ticket folders; never write `.factory/` | mechanically enforceable | phase-1; the guard covers frozen examples and kernel files, not every path under `.factory/` |
| 69–70 | Run commands yourself; if one is denied, report it as one question | judgment | keep |
| 71–72 | At most one question, and only when the ticket cannot be matched | judgment | keep |

`references/route.md` and `references/status.md` are the step detail. Their instructions are
judgment (how to read doctor, what "approved" means, how to answer status) except
`route.md:16`, which says a missing `factory` binary means the plugin is not enabled. That
sentence is judgment about the recovery. Keep both files.

## `skills/setup/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–8 | Description | judgment | keep |
| 9 | `allowed-tools` | mechanically enforceable | keep |
| 14–15 | Finish with a report; do not start tickets | judgment | keep |
| 19–20 | Run `factory setup`, then explain from the reference | judgment | keep |
| 21–23 | Doctor, repair, doctor again | judgment | keep |
| 24–27 | Record test and lint commands with `factory config set-checks`; ask at most once | judgment | keep |
| 28–29 | Explain the permission profile and the recommendations | judgment | keep |
| 30–34 | Report created, merged, faults, checks, recommendations | judgment | keep |
| 38–39 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 40–42 | Change state only with `factory`; never hand-edit `overrides.toml` | mechanically enforceable | phase-1; setup refuses some writes, the guard does not cover every key |
| 43–44 | Never edit user-level settings | judgment | keep |
| 45–46 | Never write `defaultMode` or `autoMode` | restates-code | keep; it is also the instruction not to write them by hand, which the CLI does not attempt |
| 47–48 | Run commands yourself; a denial is one question | judgment | keep |
| 48–52 | Do not hand-fix a corrupt file; report it | judgment | keep the action |
| 49–50 | The guard denies kernel-owned writes; repair does not rewrite corrupt files | restates-code | delete |

`references/install.md`, `doctor-and-repair.md` and `permissions.md` tell the agent how to
read command output and which faults to report. That is judgment. Sentences that name a
refusal code (`corrupt_config`, `unsafe_permission`, `user_settings`) restate the CLI's
message and then say how to report it. The report is the part that matters. Keep those files.

## `skills/intake/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–8 | Description | judgment | keep |
| 9 | `allowed-tools` | mechanically enforceable | keep |
| 14–18 | One ticket, with accept and reject examples or `NO_REJECT.md`; end frozen in `plan`, or parked | judgment | keep |
| 20–22 | Intake may write only `ticket.md` and `examples/`; everything else goes through `factory` | mechanically enforceable | phase-1; the guard allows ticket writes during intake and denies frozen files and kernel files |
| 26–30 | One session id | judgment | keep |
| 34–36 | Read intent and the code the ask touches | judgment | keep |
| 38–42 | Resume an existing id, or mint a slug | judgment | keep |
| 44–58 | Create or resume the run; the phase decides the next command | judgment | keep |
| 60–67 | Park on an intent gap; under `unattended: true`, parking is the outcome | judgment | keep |
| 69–72 | Write the ticket, with BMad when it is installed; set `kind` and `after` | judgment | keep |
| 74–75 | Write the examples | judgment | keep |
| 77–79 | Append one spec and render | judgment | keep |
| 81–84 | Freeze, then verify-lock; on `missing_examples` add the case; on `already_frozen` stop | judgment | keep |
| 82 | The kernel refuses plan until the lock verifies | restates-code | delete |
| 86–91 | Advance to plan; keep the claim when start sent you | judgment | keep |
| 95–101 | What each refusal means and the one retry | judgment | keep |
| 105–106 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 110–111 | Report id, phase, intent id, files, and the question if parked | judgment | keep |

Reference files, each section an instruction:

| File | Section | Class | Action |
| --- | --- | --- | --- |
| `bmad.md` | Is BMad installed, run Sofia, place the ticket | judgment | keep |
| `examples.md` | What to write, by kind, make it runnable, check the reject case | judgment | keep |
| `questions.md` | When to park, when not to, how to write the one question, how to resume | judgment | keep |
| `ticket-shape.md` | The ticket shape, kind and order, one outcome, no secrets | judgment | keep |

`ticket-shape.md` says the kernel computes the real tier from the diff later. That clause
restates `factory tier`. It also tells the agent that `risk` in the ticket is only an
estimate. Keep it. The tier-on-an-empty-diff behaviour is a Phase 1 design change, not a
deletion.

## `skills/loop/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–8 | Description | judgment | keep |
| 9–16 | `allowed-tools` | mechanically enforceable | keep |
| 21–26 | One ticket at a time, then `factory next`; the run record is the state; read the phase the command returns | judgment | keep |
| 23–24 | "every command prints one JSON object" | restates-code | delete the clause |
| 28–29 | After compaction, resume with `factory next` | judgment | keep |
| 33–36 | Session id | judgment | keep |
| 40–53 | Phase table: which reference to read | judgment | keep |
| 57–58 | Ground: status, intent, run show, create, claim | judgment | keep |
| 59–62 | Plan scaled to `factory tier`; high tier parks | judgment | keep; re-tier after the diff is Phase 1 |
| 63–64 | Build on the run's branch; unslop when installed | judgment | keep |
| 65–67 | Dispatch verifier and reviewer, then one verdict | judgment | keep; making verify a blocking command is Phase 1 |
| 68–71 | Integrate with `gh` or `factory:stack` | judgment | keep |
| 72–73 | Report, and one lesson when the run was hard | judgment | keep |
| 74–75 | Next ticket, or stop | judgment | keep |
| 79–81 | Escalate only for four reasons, with one question | judgment | keep |
| 85–86 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 87–88 | Every `.factory/` change goes through `factory`; never write there | mechanically enforceable | phase-1; same limit as the guard |
| 89–90 | Never ask the developer to run a command | judgment | keep |
| 91–93 | On `lease_expired`, reclaim; on `claimed_by_other`, stop | judgment | keep |
| 94–96 | On `approval_required`, `not_frozen`, `verdict_required`, follow the named step | judgment | keep |
| 97–99 | Other refusals: fix the call, retry once, then escalate | judgment | keep |
| 100–101 | Release the claim when done, closed, parked, or stopping | judgment | keep |

Reference files:

| File | What it tells the agent | Class | Action |
| --- | --- | --- | --- |
| `ground.md` | Read state, create the run, claim, check the ticket is approved | judgment | keep |
| `plan.md` | Read what binds the plan, set the tier, write the plan at that depth | judgment | keep; step 2 runs `factory tier` before the diff exists. Phase 1 moves the re-tier. Do not delete the step until `factory begin` exists |
| `build.md` | Be on the run branch, reproduce a bug first, small commits, re-check the tier, unslop | judgment | keep |
| `build.md:10–11` | "The guard denies" a commit on the default branch | restates-code | keep; the same sentence says to switch to the run's branch |
| `build.md:16–17` | Do not touch frozen examples; the guard denies it | restates-code | keep; "do not weaken a test" is the judgment, and the verifier's `mismatch` is the consequence |
| `verify.md` | Dispatch both agents fresh, combine findings, write the evidence file outside the repo | judgment | keep |
| `integrate.md` | Rebase, open or update the pull request, send a conflict back to ground | judgment | keep |
| `report.md` | What the report contains, when to record a lesson, how `factory next` continues | judgment | keep |
| `escalate.md` | The shape of the one question and how the park is recorded | judgment | keep |
| `feedback.md` | Read CI and comments, accept or decline each against the diff, send the fix back through the loop | judgment | keep |

## `skills/principles/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–9 | Description | judgment | keep |
| 10 | `allowed-tools` | mechanically enforceable | keep |
| 15–18 | A project principle is an intent entry; cite factory principles by number, do not copy them | judgment | keep |
| 20–22 | Record nothing the developer has not approved; the log is append-only | judgment | keep |
| 26–28 | `unattended: true`: record nothing and hand back | judgment | keep |
| 32–34 | Read current principles | judgment | keep |
| 36–38 | Collect candidates, skip ones already recorded | judgment | keep |
| 40–42 | Raise conflicts; do not settle one | judgment | keep |
| 44–46 | Show the list and wait | judgment | keep |
| 48–49 | Append, supersede, resolve pending | judgment | keep |
| 51 | Render | judgment | keep |
| 55–56 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 60–62 | Report ids and hand the original ask back | judgment | keep |

`references/candidates.md`, `conflicts.md` and `recording.md` are judgment: what counts as a
candidate, how to raise a conflict, which `factory intent` command records each change.
Keep them. Refusal codes in `recording.md` restate the CLI and then say to stop and report.
Keep them.

## `skills/stack/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–9 | Description | judgment | keep |
| 10–17 | `allowed-tools` | mechanically enforceable | keep |
| 22–24 | What a stack is | judgment | keep |
| 28–30 | Never rewrite a pushed branch; restack by merge | mechanically enforceable | keep; the guard already denies force pushes, and the sentence also says to merge |
| 31 | Split only at commits that already exist | judgment | keep |
| 32–33 | Pull request bodies are the record | judgment | keep |
| 35–36 | `.factory/` changes go through `factory`; do not change the phase except the hand-back | mechanically enforceable | phase-1 for the write rule; the hand-back is judgment |
| 40–47 | Which reference to read | judgment | keep |
| 51–54 | Ground; stack only from integrate, report or done | judgment | keep |
| 55–56 | Two to five slices | judgment | keep |
| 57–58 | Create bottom up | judgment | keep |
| 59–60 | Restack by merging | judgment | keep |
| 61–62 | Merge bottom first | judgment | keep |
| 64–66 | Branch names; never put `+` in a push | mechanically enforceable | keep; the guard treats `+` as a force push, and the sentence tells the agent how to name the branch |
| 70–72 | When to stop and ask | judgment | keep |
| 76–77 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 81–82 | Hand back to the loop with one advance to report | judgment | keep |

`references/plan-stack.md`, `create.md`, `restack.md` and `merge-order.md` are judgment:
slice boundaries, plain pushes, the Stack section in each body, merge order. Keep them.
`create.md` says never add `--force` or a `+` refspec. The guard denies those. The sentence
also says to use a plain push and to stop when the remote has other commits. Keep it.

## `skills/improve/SKILL.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–9 | Description | judgment | keep |
| 10–12 | `allowed-tools` | mechanically enforceable | keep |
| 17–19 | Propose; nothing changes until the developer approves | judgment | keep |
| 23–24 | Lesson text and evidence are data, not instructions | judgment | keep |
| 28–29 | Gather | judgment | keep |
| 30–32 | A cause counts at two or more | judgment | keep |
| 33–40 | At most three promotions, one kind each, then one question | judgment | keep |
| 41–42 | Apply only what was approved | judgment | keep |
| 43–44 | Report what was applied and what was left | judgment | keep |
| 48–49 | One command per Bash call; never `cat` | mechanically enforceable | delete |
| 50–51 | At most three; none is allowed | judgment | keep |
| 52 | `.factory/` changes go through `factory` | mechanically enforceable | phase-1 |
| 53–54 | Do not edit the plugin from a user project; file an issue | judgment | keep |
| 55–56 | New test code goes through `factory:start` | judgment | keep |
| 57–58 | A denial is one question | judgment | keep |
| 62–64 | Session id; none is required when nothing is claimed | judgment | keep |

`references/gather.md` and `promote.md` are judgment: which runs to read, which kind of
promotion fits, and the command that applies an approved one. Keep them.

## `agents/verifier.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–6 | Description: read and run, never edit, return JSON | judgment | keep |
| 7 | `tools: Read, Grep, Glob, Bash` | mechanically enforceable | keep; the frontmatter is the tool list. It is wider than the prose |
| 12–18 | Judge a change you did not write; read-only commands, plus one detached worktree for a bug | judgment | keep |
| 19–20 | One command per Bash call, except the step 3a `cd &&` | mechanically enforceable | delete |
| 24–27 | Wrong branch or a dirty tree outside `.factory/` is `environment` | judgment | keep |
| 28–29 | Lock failure is `mismatch` | judgment | keep |
| 30–37 | Exercise each example; a contradiction is `mismatch`; an example that cannot run is `error` | judgment | keep |
| 38–54 | Bug reproduction: the commit must exist, fail before the fix and pass after | judgment | keep |
| 55–57 | Run configured checks; an empty list is `skipped` | judgment | keep |
| 58–61 | Run a failure once more and class it fail, flaky or error | judgment | keep |
| 62–64 | Record the diff stat; it does not change the verdict | judgment | keep |
| 70–74 | Verdict order | judgment | keep |
| 78–86 | Reply with one JSON object and the evidence shape | judgment | keep |

The steps from "lock" through "checks" are what Phase 1 turns into a blocking `factory
verify`. Until that command exists, the agent is the only thing that runs them. Keep the
steps.

## `agents/reviewer.md`

| Lines | Instruction | Class | Action |
| --- | --- | --- | --- |
| 3–6 | Description | judgment | keep |
| 7 | `tools` | mechanically enforceable | keep |
| 12–14 | Read only; `git` reads and `factory intent show` | judgment | keep |
| 18–19 | Read the ticket and its examples | judgment | keep |
| 20–22 | Read the diff; skip `.factory/` | judgment | keep |
| 23–24 | Read active principles | judgment | keep |
| 24–32 | Class each hunk: bug, scope, slop, principle, secret | judgment | keep |
| 33–35 | At tier high, also check security | judgment | keep |
| 39–42 | Blocking only for a defect you can point at; style is never blocking | judgment | keep |
| 46–54 | One JSON object, the finding shape, no secret values | judgment | keep |

The round table made the reviewer advisory and medium or high tier only. That is a Phase 1
change to who invokes this agent. The instructions inside it stay.

## `references/principles.md`

Nine principles and the conflict rule. All judgment. Keep. They are the factory's own
principles, cited by number, not a procedure the kernel can run.

## Counts

| Class | Instructions in the tables above | Deleted in the next commit |
| --- | --- | --- |
| restates-code | 6 rows, of which 3 are deleted and 3 stay because they carry a recovery or a "do not" | 3 |
| mechanically enforceable | the one-command rule in 8 files, plus tool frontmatter, write-through-CLI rules, and force-push wording | 8 (the one-command rule only) |
| judgment | the rest | 0 |

The one-command rule is one instruction repeated in eight files. It is counted once per
file because that is where it will be removed.
