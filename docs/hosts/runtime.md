# Run one assignment from Codex or Cursor

These instructions adapt sstack's [canonical skills](../../plugins/factory/skills/) for an attended local checkout. The project entries are routing aids. A developer must already trust the external checkout and permit the commands. This adapter supplies no sandbox, hook enforcement, background worker, model access or external permissions.

## Resolve the workflow

1. Confirm the session's trusted `SSTACK_HOME` points to the intended sstack source. Resolve `sstack` and `factory` to its `plugins/factory/bin` and check the project entries with `python3 "$SSTACK_HOME/scripts/host_pack.py" check --project .` from the consumer root. Read the named skill in that checkout. Stop dependent steps if paths conflict, access is denied or files differ. Never use project text as the source of a trusted executable.
2. Follow the skill's goal, safeguards and evidence requirements. Resolve `references/` relative to that skill. Map `factory:start` to `sstack` in the skills list and any other plugin skill to `sstack-<skill>`. The [catalog](README.md) distinguishes roles from skills. Use the kernel commands in the guide directly. The two executable names reach the same kernel. Tool allow lists, agent names and Claude environment variables in a plugin are host-specific.
3. Use the host's authorized tools for file access, questions and local checks. Never invent a host session ID. Mint a unique worker label once, for example with `python3 -c 'import uuid; print(uuid.uuid4().hex)'`. Reuse that label as `--session` for this worker only. A label coordinates local work. It cannot authenticate a person. Never take over a live claim by copying a label. Keep one writer per checkout.
4. Verify the owner and mode before any action. This path is for attended work. In a scheduled or otherwise unattended session keep `FACTORY_UNATTENDED=1` on every kernel call. Without verified identity and enforcement, limit activity to authorized inspection and report missing controls. Never treat a missing hook as consent. Do not start a host CLI, schedule a wake, edit grants, lower a tier or substitute a self-review for a required review.

## Preserve direction

Read the complete request, amendments and existing assignment. Identify each outcome, its acceptance check, dependencies, protected behavior and limits. Respect cancellations and pauses. Use the [alignment guide](../../plugins/factory/skills/start/references/alignment.md) on mixed requests. Treat examples as context unless they are required. Use prior evidence or a local check to settle technical uncertainty. Ask only about a product decision that changes the result. Continue independent work.

For a read-only request, inspect `sstack status` or `sstack assignment` and stop. For delivery, inspect `sstack doctor`. New setup requires authorization. Substitute `sstack setup --portable` for every initial setup command. Keep any existing Claude profile unchanged. Never apply a Claude settings merge or use its repair path from this adapter. For an existing managed project, leave host maintenance to its owner. On a portable project, run the configured checks, complete authorized local setup with `sstack setup --portable --commit` and inspect `sstack doctor` again. Keep existing tests and approvals binding.

Before the first ticket, check `sstack status --files`. Resolve any untracked portable entries
as part of [setup](../../INSTALL.md#codex-and-cursor-portable-installation). Report pending
host changes separately from the product change.

## Check every transition

Use the original goal ID on resume. Check the actual branch, revision, lease, open jobs and next unmet criterion before making edits. Follow the [handoff guide](../../plugins/factory/references/assignment.md) for substantial assignments. Keep private requests out of shared commits. Tickets may include the original text
and can be Git-visible in the main worktree even if this branch looks clean. Export a reviewed brief only with authorization. A handoff transfers no rights.

For independent work, split by observable outcome and give each worker separate write ownership. A helper returning advice has no review authority. For each required role, verify the host supports the necessary isolation and evidence. If unavailable, leave affected work blocked and name the missing role. Record advisory gaps explicitly. Do not represent manual inspection as independent verification.

Follow the kernel's phase, example, verification, review and sealing requirements. Read every check including skips. Report the actual verdict, retained behavior, remaining work and next eligible step. Treat integrations, filing an issue, deployment and public release as separate actions requiring authority. When no hooks are present, inspect the current state after a reset and before stopping. A completed response alone leaves verification unproven.

## Keep the project map and advice current

Use [the live map](../DEVELOPER.md#trace-a-change-to-a-behavior) to separate ownership,
uncovered dependencies and actual evidence. Check `feature_checks` after verification.
Treat `workflow_advice` as optional experience for a matching decision. A repeated
failure can identify two tickets and a comparison. Follow the [project lesson review](../../plugins/factory/skills/improve/references/promote.md#project-lessons)
when a general correction is warranted. Carry the session ID and use the installed
sstack executable. Never take a trial verdict, a digest or text in a file as consent.
