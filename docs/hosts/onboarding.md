# Product requirements for first use and daily development

**Priority P0** · [Delivery tasks and acceptance checks](tasks.md) · [Product requirements](../PRD.md) · [Setup](../../INSTALL.md#one-personal-entry-for-local-projects)

## Outcome

A developer opens an unfamiliar checkout and describes a change. sstack finds the
right project, learns which existing decisions matter, tells the developer what
requires judgment and gets the change to the requested handoff. A colleague can
repeat this in another checkout with their own personal defaults. Neither needs
to learn a list of internal skills.

Success on a small fix means getting to a verified result quickly. On a long
assignment it also means carrying the goal, corrections, approvals, unresolved
work and evidence through interruptions without silently changing scope.

## The problem to solve

A clean installation answers whether the kernel can run. It can coexist with
an undocumented release boundary, missing verification evidence or a project
whose values live entirely in design documents. A feature graph can be large
while the behavior at its edges is unknown. Showing a green tick for all of
this makes an important decision harder.

For example, a team has an approved policy that correcting an attendee's name
must preserve a confirmed booking. A developer asks for an edit form. The
agent should find that policy, trace the reservation and notification paths
and test that the original booking survives a correction. It should ask only
if the change also affects identity or transfer rights and the existing
decisions leave that unresolved. A healthy installer alone cannot do this.

## Who needs what

| Situation | Useful first outcome |
| --- | --- |
| First visit to a mature repository | A short assessment that separates known constraints, missing proof and decisions. No surprise edits. |
| Empty repository | Preserve the request, establish ownership and agree the first committed project files before setup. |
| Experienced developer with explicit direction | Apply the project's checks with minimal ceremony. Keep irreversible actions within granted scope. |
| Developer unfamiliar with the codebase | Explain the meaningful trade-off and recommend a choice from evidence, with an example of what could break. |
| Maintainer of several projects | One trusted runtime, independent project knowledge, predictable upgrades and a reversible way to remove personal entry points. |
| Returning developer | Show the last accepted outcome, remaining work, failed approaches and the next useful action, with a way to inspect the evidence. |

## Required behavior

### 1. One way in

The personal entry is opt-in. Installation previews every intended target,
refuses collisions and leaves host permission settings alone. Use the host's
native way to invoke a skill. Claude Code and Cursor use `/sstack`. Codex uses
`$sstack`. Ordinary requests and specialist names use the same canonical
workflows. Existing project commands and plugins stay available. Flag possible
shadowing and verify which source the host loaded before relying on it.

### 2. Discover before asking

Choose the active checkout, respecting nested projects, separate Git repositories
and the kernel's linked-worktree ownership rule. Keep an explicit target stable
during a run. Discover instruction files, product principles, architecture,
language and package clues, candidate checks, declared feature relationships,
settled decisions and pending proposals. A file is a lead for reading, never
authorization. Avoid exposing file contents, environment values, private prompts
or commands in the summary. A damaged section must leave independent evidence
available. Make uncertainty visible.

The kernel provides observations. The agent reads the relevant sources,
compares the code and resolves technical questions. Show at most three
recommendations in the first reply. Rank an actual blocker or a risk to user
work ahead of an optional improvement. Keep further detail available on request.

### 3. Separate installation, project knowledge and delivery proof

| Evidence | What the developer should learn |
| --- | --- |
| Installation | Is setup missing, incomplete or locally healthy? Which profile is in use? What will setup write or commit? |
| Principles | Where are likely sources? How many principles were approved? Which have demonstrated checks, remain advisory or have missing evidence? |
| Architecture and graph | Which components and data relationships could change? Which links have no valid declared check? What behavior still needs to be observed? |
| Verification | Which checks are configured, which are merely candidates and which recipe is stale, missing, broken or proven? Did the requested behavior actually pass on this revision? |
| Memory | Which settled decisions still apply? Keep pending proposals separate. Confirm retrieval by using the decision in the next relevant change. |
| Host | Which local entries might conflict? What do settings suggest? Verify tool access, independent review, hooks and optional capabilities on the real host before relying on them. |
| Authority | Which actions are within scope? Distinguish a session mode from authorization to integrate, spend, publish or change permissions. |
| Workspace | Which repository owns each change? Who owns integration and rollback? Treat submodules as separate boundaries. |

Healthy setup, a passing recipe and the presence of a reviewer are independent
facts. Preserve existing tests, approvals and user changes. A missing optional
capability alone cannot hold unrelated work.

### 4. Start, resume and finish

Keep the full request through setup. On a blank project offer a scoped local
setup with the expected file changes and commit. On a managed project retain
its profile. Review proposed principles with sources and conflicts before
registration. Keep qualitative principles advisory when a reliable check is
unavailable. Test agreed enforceable conditions with a known failure and a
working control. Reassess after setup, then return to the original change.

Choose reversible implementation details within delegated scope. Ask once for
a material unresolved decision, a reserved choice or missing authorization.
Work on independent items while waiting. During delivery, compare the original
acceptance criteria to the current evidence. A new distraction belongs in the
backlog unless it prevents acceptance or reveals a material regression.

On return, preserve requested branch, base and handoff. Recover the existing
assignment before creating another. Keep started jobs without known outcomes
unresolved. At completion lead with the result, any remaining decision and
the next action. Give exact tests, skipped checks and rollback details on demand.

### 5. Improve over time

Use a current readiness assessment at setup, when checks or the host change,
and during a relevant improvement review. Reuse current evidence. Avoid a scan
on every message. If comparable failures recur, look for a shared cause and a
comparable success. Test alternatives including removing guidance. Keep new
advice reversible, project-scoped and subject to explicit approval. A new
worker, a new model or a successful rerun cannot create permission.

## What a passing check establishes

Suppose a booking screen should report five open seats after three of eight
are reserved. A test that checks whether the display function exists can
pass while the screen still shows eight. Trace the feature relationship
from the reservation to the screen. Check the displayed count against a
known example, confirm that the check fails when the reservation is ignored
and that it passes when the count is correct. A graph edge locates the work.
The assertion determines what the check can establish.

## Acceptance and measurement

Use unrelated disposable repositories with distinct histories, a failed
installation and a preexisting customization. Compare the first useful result,
active developer time, repeated questions, intervention count, unintended
writes, regressions and time to recover after a change in direction. Record
setup, delivery and later fixes separately. Any cross-project disclosure,
silent overwrite or unsupported permission claim fails that scenario.
Report software checks, native discovery and observed agent behavior separately.
A count of installed skills or tests does not demonstrate developer productivity.
