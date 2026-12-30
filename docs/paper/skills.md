# One-off skills and persistent work in sstack

“Clean up the booking code” and “make sure free reservations survive cleanup” sound
similar. The first request may end with a smaller diff and a test result. The second
needs an observable rule, a change and a check that can run again next release.
The distinction matters when counting [what a developer can ship](README.md).
Several skill calls may contribute to one outcome.

A **one-off** has a stopping point the caller can name. It may edit source, record
evidence or publish an issue. A **run** keeps the ticket, branch, base revision, claim,
phase and history across sessions. To pick up an interrupted change, the agent reads
`factory run show <id>` and [recovers the original assignment](../../plugins/factory/skills/loop/references/continuity.md).
A useful side finding alone gives it no reason to expand that assignment.

## Before the first change

Spend the first working session with the person who can decide what the product should do. Use the product itself to settle one consequential question.

1. **Inspect the current behaviour together.** Run a representative journey and read its tests. Ask the agent to point out a case that the examples do not settle. Confirm which failures already exist.
2. **Pick the outcome that matters.** Show a concrete pair of possible results. For a free booking, does the ticket survive the nightly cleanup? The developer chooses, including any exceptions. Record unapproved guesses as assumptions.
3. **Write a check that can disagree.** Capture the behaviour across the boundary where the mistake appears. Check the current baseline and use a separate fault to show that the check can detect a failure. A test that ends at booking never observes cleanup.
4. **Agree on the handoff.** Map the feature to its readers, set the approval route, and name who can integrate. Ask a fresh session to locate the rule and identify the test without prompting it with the answer.
5. **Measure what setup cost.** Record time reading, discussing and maintaining the decision. Revisit it only when new evidence, a change of intent or a failed check warrants that effort.

When the developer reverses a checked rule, explicitly supersede the previous entry. Run `factory principle show`. Its `coverage_gaps` list identifies checked decisions whose current replacement remains advisory. A warning names the previous and current IDs. Establish the new check and rerun verification. See the [recording guide](../../plugins/factory/skills/principles/references/recording.md) and [controlled comparison](research/correction.md).

## Which skill to call

The [host catalog](../hosts/README.md) maps each skill below to the Codex and Cursor project entry and lists the independent roles and checks. The [portable runtime](../hosts/runtime.md) explains which evidence has to come from the active host.

The [marketplace](../../.claude-plugin/marketplace.json) declares four plugins. Their
manifests list 16 skills. This inventory describes the current source tree. The
[architecture](../ARCHITECTURE.md) still marks some features, including `help` and
`audit`, as pending approval. Each skill name links to its instructions.
The slash forms are Claude Code skill names. The [`sstack` executable](../../plugins/factory/bin/sstack)
forwards shell commands to [`factory`](../../plugins/factory/bin/factory) and shares its records.

### Core workflow

The [core plugin](../../plugins/factory/factory-module.json) includes nine skills.
Start with `/factory:start` for delivery. A separate intake step is optional.

| Skill | When to call it | Result or handoff |
| --- | --- | --- |
| [`/factory:help`](../../plugins/factory/skills/help/SKILL.md) | Find out what is configured or where to begin. | Cites diagnostic evidence and passes a build request to `start` in the caller's words. |
| [`/factory:setup`](../../plugins/factory/skills/setup/SKILL.md) | Initialize a project, repair setup or register checks. | Reports health, permissions and check commands. Commits setup files locally. |
| [`/factory:principles`](../../plugins/factory/skills/principles/SKILL.md) | Set or revise a rule that applies across tickets. | Records approved entries in project intent and identifies conflicts and superseded rules. |
| [`/factory:start`](../../plugins/factory/skills/start/SKILL.md) | Request a change, take the next ticket or ask for status. | Answers status directly. For a change, opens or resumes work, records assumptions and follows the selected route to verification. |
| [`/factory:intake`](../../plugins/factory/skills/intake/SKILL.md) | Prepare a specification and executable acceptance examples. | Freezes the examples and hands off at planning, or parks the run with a question. A ticket-only request releases the claim. |
| [`/factory:loop`](../../plugins/factory/skills/loop/SKILL.md) | Continue a ticket, fix failing checks or address review. | Follows the recorded phase through build, verification, review and integration. Reports the outcome or blocker. |
| [`/factory:stack`](../../plugins/factory/skills/stack/SKILL.md) | Split verified work into dependent pull requests or update their bases. | Checks the slices and records the bottom-first order in each pull request. Returns integration work to the loop. |
| [`/factory:audit`](../../plugins/factory/skills/audit/SKILL.md) | Inspect setup, harness settings, instructions, comments, documentation or dead code. | Saves cited findings and coverage gaps without editing project source. Selected findings can become tickets on request. |
| [`/factory:improve`](../../plugins/factory/skills/improve/SKILL.md) | Investigate repeated failures or assess a proposed skill. | Proposes up to three changes with evidence. A workflow change goes to a separate trial decision. |

### Optional modules

Each module depends on the core and uses the kernel CLI to change factory records.
The [design module](../../plugins/factory-design/factory-module.json)
has five skills. [Bug intake](../../plugins/factory-bugs/factory-module.json) and
[ship readiness](../../plugins/factory-ship/factory-module.json) each have one.

| Skill | When to call it | Result or handoff |
| --- | --- | --- |
| [`/factory-design:design`](../../plugins/factory-design/skills/design/SKILL.md) | The design concern is still broad. | Routes to a specialist or starts a full assessment with a smell audit. |
| [`/factory-design:smell-audit`](../../plugins/factory-design/skills/smell-audit/SKILL.md) | Measure structural problems across a codebase. | Scores 23 smells, cites measurements and suggests first moves for the worst scores. |
| [`/factory-design:refactor`](../../plugins/factory-design/skills/refactor/SKILL.md) | Remove a measured smell while preserving behaviour. | Orders and applies small moves with tests after each one. |
| [`/factory-design:pattern-judgment`](../../plugins/factory-design/skills/pattern-judgment/SKILL.md) | Decide whether a named design pattern fits an existing problem. | Explains whether the pattern is present, intentionally absent or harmful to add. |
| [`/factory-design:unslop`](../../plugins/factory-design/skills/unslop/SKILL.md) | Clean a specific diff or path. | Removes safe items and lists applied, reported and skipped changes with test results. |
| [`/factory-bugs:report`](../../plugins/factory-bugs/skills/report/SKILL.md) | File or update a GitHub issue. | Includes a failing check or records the attempts and asks what is missing. Removes any temporary check. A fix starts separately through `start`. |
| [`/factory-ship:check`](../../plugins/factory-ship/skills/check/SKILL.md) | Assess one run and its pull request. | Returns `ship` or `hold` with blockers and fixes. Leaves repairs to `loop` and stops before merging. |

## Who decides what

A **skill** guides the agent through a job. A **role** gives a separate reader one
question. The [stand-in](../../plugins/factory/agents/stand-in.md) weighs guesses against
recorded decisions. The [reviewer](../../plugins/factory/agents/reviewer.md) submits
reproducible defects. The [verifier](../../plugins/factory/agents/verifier.md) gives a
second opinion on request. [Limits](../../plugins/factory/agents/limits.md) identifies
restrictions a change adds. [Ahead](../../plugins/factory/agents/ahead.md) suggests three
possible next requests and starts none.

The **kernel** controls [run transitions](../../plugins/factory/factory_cli/runs.py).
It [runs checks](../../plugins/factory/factory_cli/verify_run.py), [compares proven review findings with the base](../../plugins/factory/factory_cli/review.py)
and [binds a pass to the patch](../../plugins/factory/factory_cli/binding.py).
An edit after verification can therefore prevent sealing. [Host hooks](../../plugins/factory/hooks/hooks.json)
call the guard, restore context, checkpoint work and check whether a session can stop.
The availability of these hooks and separate readers depends on the host.

## Two one-off requests on the same change

**“Clean up the diff in booking.py.”** Suppose an unused import sits beside a fallback
that treats a missing payment as an abandoned reservation. `/factory-design:unslop`
checks callers, [lists both findings](../../plugins/factory-design/skills/unslop/references/list-format.md)
and runs the existing tests. A failing baseline stops the edit.
It can remove the unused import and retest. Changing the fallback would change which
reservations survive, so it reports that item. The skill leaves run state alone.
Inside a ticket, the [build instructions](../../plugins/factory/skills/loop/references/build.md)
can call this same skill before verification. The loop still owes a check of the
requested behaviour, such as a free reservation that remains confirmed after cleanup.

**“Can I merge the booking fix?”** Suppose the run passed, its examples match their
lock and all required evidence is favourable except for one unresolved review thread.
`/factory-ship:check` [collects the evidence](../../plugins/factory-ship/skills/check/references/gather.md)
and refreshes the stored risk tier. The [report program](../../plugins/factory-ship/bin/factory-ship-report)
returns `hold` with `review_threads` as the blocker. The program exits 0 for both `ship`
and `hold`, so a caller must read the JSON. The loop can address the comment and
verify any changed patch before another assessment. Even a verified fast change with no frozen examples
can receive a [hold for a missing lock](../../tests/test_module_ship.py). The [ship study](research/ship.md)
checks 46,656 combinations and traces a repair for two missing branch names.

## How a skill earns a place

**“Why do we keep repairing bookings?”** Ask `/factory:improve` to investigate.
[`sstack improve --brief`](../../plugins/factory/factory_cli/improve.py) starts with up to
three recurring checks, prioritising unresolved cases. Each lead gives two example tickets
and, when available, a ticket where the same check passed without a recorded failure.
Use `sstack improve --brief --ticket <id>` to focus on repeats involving one ticket.
Open a cited ticket with `sstack run show <id>`. If the count exceeds the displayed list,
`sstack improve` includes the remaining labels and the IDs of active lessons.
[The replay study](research/triage.md) shows how much history each view leaves out.

A retry on one ticket counts once. A later pass on an unrelated check leaves the original
failure unresolved. To decide whether a workflow change would help, compare two independent
failures with a success. Suppose a booking change and a voucher change both missed the
code that reads a field. A similar invoice change traced its reader and passed. A reasonable
proposal is to identify a downstream reader when planning a change to a field.

**“Would that save us work without breaking anything?”** Approve a limited comparison
if the proposal is worth testing. Keep the existing workflow in place. Agree on one metric,
a minimum gain, the time budget and which behaviours must survive. Compare both workflows
on a request held out from design, a separate handoff and an unaffected task of similar scope.
Use the same tools, permissions, checks and limits. Preserve failures and repair costs.

Once the comparison is complete, `sstack improve --trial < comparison.json` evaluates
the supplied results. The [example file](../../plugins/factory/skills/improve/references/comparison.json)
uses invented figures. Both workflows complete three tasks. Developer time falls from
240 to 165 seconds, beating a 60-second threshold. The result is `review`. Leave the
unaffected task's protected checks unverified and it becomes `hold`. Break a protected
behaviour on that task and it becomes `reject`, despite the time saved. The
[trial guide](../../plugins/factory/skills/improve/references/trial.md) gives the full rules.

Neither command runs an experiment or installs a change. The [investigator pilot](research/investigator/README.md) includes a replayable comparison.
The developer checks the
measurements and decides whether to adopt the proposal. Agree on a rollback plan and
when to revisit the benefit on later releases. Publication needs separate permission.

## Maintaining an approved skill

1. **Maintain the source.** Follow the [skill standard](../SKILL-STANDARD.md).
   Give the skill one job, a matching folder name and explicit triggers. Keep
   `SKILL.md` within 120 lines and load detailed references only as needed. Update
   the module manifest and [architecture inventory](../ARCHITECTURE.md) together.
   Include positive and negative trigger cases, a behaviour case and independent review.
2. **Release through the project.** The [repository gate](../../scripts/check.sh)
   checks documentation, tests, skill lint, manifests, JSON and home paths. Run
   host evaluations in an isolated checkout. [Release one version](../../CONTRIBUTING.md#versions-and-releases)
   across the marketplace, plugins and kernel. Revisit the measured cost on later runs.
