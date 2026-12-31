# Turn a demonstrated app action into a project check

Use this only for an outcome the current tests miss. Start with the project's
existing test or run guide if it covers the action. Keep the normal example,
test, review and verification steps.

## Find or demonstrate the check

Run `factory feature affected --file PATH` for the proposed change. Inspect
`factory feature show ID` for the reader that sees the result, including
skipped features. Follow its project check in `files`. Trace unmapped readers
in the app. A listed path or command grants no permission.

Choose one action from the ticket and the last visible effect that matters.
Check the owner's scope and the actual tool permissions before using the app,
even on replay. Use the project's approved local launcher and disposable data.
For missing access, an unsafe target or a required external effect, leave that
observation unverified and follow the [escalation rules](../skills/loop/references/escalate.md).
Never substitute a live account. Continue independent authorized checks.

Observe the base before editing when possible. Repeat on the change with the
same inputs, settings and observer starting from fresh state. Read the actual
output, including any later reader. Report missing baseline evidence. Clean
up only the disposable resources you created, including after failures.

## Save a procedure when the owner wants reuse

Draft it from the observed steps in the project's existing guide or
`docs/verification/ID.md`. Keep app details in that project. Give a fresh worker
enough to replay the action without the original conversation. When the
project already has a safe local automation tool, use it to capture repeatable
steps in a small project helper. Otherwise describe the actions and observations
directly. Have the project maintainer review the draft before sharing it.

| Include | What to write |
| --- | --- |
| Owner and scope | Feature ID, maintainer role, trigger paths, upstream data, outcome the tests miss |
| Setup and limits | Required tools and permissions, safe target, fixture, launch, readiness check and stop conditions |
| Action and control | Exact steps, positive result, negative or repeat case, expected output at the consumer and behavior to preserve |
| Replay and cleanup | Base and candidate procedure, how to identify a failure, undo fixture effects and verify cleanup |
| Evidence | Where to retain each attempt privately, including revision, inputs, expected and observed result per case and gaps |

Replay the draft on a clean fixture. Check a known failure where safe. Keep the
failed observation alongside later repairs. Use [progress](progress.md)
for a short, safe finding on an active claim. Keep raw traces private. Report
required failures or unknowns even if `factory verify` passes. Resolve them
before claiming completion. Only the kernel issues its verdict.

## Link it for the next change

With approval to update the project map, add the procedure path to the
consumer's `files`. Use `factory feature add` for a new entry or
`factory feature update` after reading the current entry. Each repeated option
replaces its entire list. Preserve prior values, status and unrelated checks.
For example, if the only existing file for `print` is `desk.py` and it already
reads `receipt.events`, link the guide and a reviewed local helper this way.

```sh
factory feature update print --file desk.py --file docs/verification/print.md --file checks/replay.py
factory feature affected --file orders.py
factory feature show print
```

Check that changing the producer reaches the reader. A manual procedure may
appear under `skipped`. Keep it manual until the project owner approves a
repeatable, noninteractive test for automatic execution on verification and
landing. Only then include its exact command with all existing `--test`
values. Leave settings, profiles, feature status and host entries unchanged.

## Preview a reusable skill

When the owner wants a skill, run `factory feature check-guide ID`. Review
`skill_md` with the maintainer. It points to the conventional procedure when
linked and summarizes the current checks. It includes the requested ID.
Keep the demonstration in the project guide so the skill can reuse it.
Check the proposed `name` for collisions before any separate install.
The preview runs no checks and creates no files. Verify discovery in the
target host separately. A draft or an installed skill proves no app behavior.
