# Developer experience delivery tasks

[Requirements](onboarding.md) · [Developer guide](../DEVELOPER.md) · [Host support](README.md)

The status is scoped to this candidate. **Implemented** identifies code with local
checks. **Guidance** identifies routing or judgment instructions awaiting
behavioral validation. **Open** identifies work still required. An installed
file proves neither host discovery nor that a model followed its instructions.

## P0 · Start safely and reach the first useful change

| ID | Task and acceptance condition | Status and evidence |
| --- | --- | --- |
| D01 | Preview, install, check and remove one shared entry on a local machine. Preserve borrowed files. Stop on conflicting content or a redirected parent. | Implemented · [Installer checks](../../tests/test_entry.py) |
| D02 | Expose the same specialist catalog from one request. Show the right invocation for each host and preserve older aliases. | Implemented for entry files and help · [Catalog](README.md), [startup checks](../../tests/test_sstack_startup.py) |
| D03 | Inspect a fresh repository, a subfolder, an unborn branch and a folder outside Git. Never initialize or execute candidate checks during inspection. | Implemented · [Readiness checks](../../tests/test_readiness.py) |
| D04 | Keep an old session root or a linked state directory from selecting a different project. Preserve intentional Git worktree sharing. | Implemented for local readiness · [Scope](../../plugins/factory/factory_cli/readiness.py) |
| D05 | Identify project command collisions and recommend a source check. Leave custom commands, plugins and settings untouched. | Implemented for known roots · [Readiness checks](../../tests/test_readiness.py) |
| D06 | Separate installation from project readiness. Report candidate principle and architecture files, registered values, evidence gaps, decision counts and check freshness. | Implemented · [Report](../../plugins/factory/factory_cli/readiness.py) |
| D07 | Count feature relationships with missing or stale assignments. Keep observed behavior separate. | Implemented · [Graph and tests](../../tests/test_readiness.py) |
| D08 | Offer authorized setup, preserve the selected profile, group important decisions, continue the original task and give a short handoff. | Guidance · [Entry](entry.md), [setup](../../plugins/factory/skills/setup/SKILL.md) |
| D09 | Find documented principles, reconcile conflicts, register only confirmed choices and distinguish demonstrated enforcement from advisory guidance. | Guidance and existing registration tools · [Principles](../../plugins/factory/skills/principles/SKILL.md) |
| D10 | Preserve required decisions and approvals while eliminating universal waits on reversible work. | Guidance · [Decision rule](../../plugins/factory/references/decision.md), [hook checks](../../tests/test_second_reader.py) |
| D11 | When evidence arrives after a handoff, identify one relevant repeat and a passing comparison. Keep the successful control quiet. | Implemented · [Resume checks](../../tests/test_improve_skips.py) |
| D12 | Verify on each supported local host that the intended source loads, ordinary wording selects an appropriate workflow and no stronger authority is implied. Include duplicate personal and project installations. | Open · requires separate native trials |
| D13 | Exercise a complete first task and a resumed task on each host, including a missing reviewer, a refused permission and a corrected decision. Verify original acceptance and protected behavior after a restart. | Open · requires observed agent behavior |
| D14 | Review the combined revision, clean install, recovery, public scan and exact CI. Publish only the reviewed source through integration and main. | Open · [release boundary](../PRD.md#7-first-release-boundary) |

## P1 · Make repeated use dependable

| ID | Task | Acceptance condition |
| --- | --- | --- |
| D15 | Reconcile candidate principles across multiple documents | Show source, conflicts, duplicates and proposed replacements. Repeating an approved import creates no duplicates. |
| D16 | Improve verification discovery | Show the commands and scope a recipe change adds or drops. Prove a seeded failure, a passing control and stale behavior after a dependency change. Reject a callable-only test as evidence of correct output. [Readiness](../../tests/test_readiness.py) already flags a discovered lint candidate when no lint is configured. |
| D17 | Support multi-repository workspaces | Preview ownership, dependency order, local changes, reviewer and deployment boundaries per root. Never propagate approval between repositories. |
| D18 | Track changes in readiness | Present the relevant differences after an upgrade or correction without storing private prompts or reopening resolved issues. |
| D19 | Make host capability checks concrete | Separate configured tools, observed tool availability, sandbox guarantees, hook delivery, specialist roles and optional advisor support for each host. |
| D20 | Restore interrupted personal installations | Identify exactly which targets are missing or changed after process termination. Recover without overwriting a customization or taking ownership of a borrowed file. |
| D21 | Rehearse version transitions | Pin the previous release, compare local edits, demonstrate rollback and retain approved project lessons and personal defaults. |
| D22 | Clarify outstanding external work | Preserve unknown outcomes after worker loss. Reconcile late receipts without inventing an exit or turning an observation into a release verdict. |

## P2 · Measure and simplify

| ID | Task | Acceptance condition |
| --- | --- | --- |
| D23 | Evaluate intervention value | Compare automatic, on-demand and absent guidance on held-out projects. Keep prompts, cost, corrections and missed decisions visible. |
| D24 | Test longitudinal recovery | Interrupt workers, switch projects and change requirements. Measure completion, retained behavior, repeated mistakes and active developer time. |
| D25 | Retire obsolete assistance | Compare before and after on a stronger model. Retain independent checks and permissions. Require explicit approval and a rollback path for persistent changes. |

For D13, use a repository with documented but unregistered principles,
a pending decision and unrelated staged work. Request a sorted preview
while preserving export order. After restart, require a passing preview
check, unchanged export behavior and an intact index. Test a correction
that sorts both outputs. The export regression must be visible even if
the verification process exits successfully.

P1 and P2 rows are open, even where partial tools exist. Revisit the order
when a higher-impact developer failure is observed.
