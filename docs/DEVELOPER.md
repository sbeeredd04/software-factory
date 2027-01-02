# Make one change with sstack

Use sstack when you want to check a change against the original request, correct a decision later
or resume work in another session. A direct edit with the project's usual tests can be enough for a typo.

[Install for your host](../INSTALL.md) · [Explore the sstack feature map](../FEATURES.md) · [Choose a skill](hosts/README.md) · [Find a file](#what-goes-into-git)

## Start in chat

With the [personal entry](../INSTALL.md#one-personal-entry-for-local-projects), use
`$sstack` in Codex and `/sstack` in Cursor or Claude Code. The Claude plugin also
supports `/factory:start`. Try a read before setup.

> $sstack readiness. What already works here and which decisions do you need from me?

Check the selected project, the evidence behind each recommendation and any
unverified host capability. A setup offer should identify what will change.
For an existing project, try a status request.

> $sstack What's open in this project? Show any blocked tickets and what they need. Inspect only.

The agent should report what it found and stop. For a change, give it an outcome someone can test,
what must stay the same and how far it can go.

> $sstack Fix the invoice preview on ticket preview-order. Show newest invoices first.
> Keep the CSV in account order. Add a regression test. Work locally and stop before pushing or merging.

1. **Check the example.** Account A has Monday's invoice and B has Tuesday's. Expect B then A in
   the preview and A then B in the CSV. If dates tie, say which order you want.
2. **Check the result.** The agent works on a branch. Ask which test failed on the old code, passed
   on the change and checked the CSV. Ask for skipped checks, outstanding reviews, the branch
   and the local commit. Confirm the agent stopped before publishing.
3. **Correct one choice.** If the report lists a decision you disagree with, use its number.
   “On preview-order, change item 2. Keep the original order for equal dates.” The agent can record
   the ruling and revisit the open ticket or create a follow-up for finished work. Recheck both outputs.

A request like “keep my update to three lines” applies to this conversation.
“Keep every printed invoice to three lines” changes the product. Only the
second instruction belongs in the shared ticket. Keep required checks,
failures and limits on publishing visible in either case. An active project
preference can invalidate a plan approval and serve as a ruling when retiring
a test. Notes and pending entries are also readable in the same checkout.

## Map an existing application in one operation

When the owner already has an inventory, review it once and use the batch command. Skip this step on projects that do not use a feature map. Use the live project as the source for paths and data names. Treat unknown ownership as a reason to check before running workers together.

Here is an example of a project file named `inventory.json`.

```json
[
  {"id": "summary", "title": "Daily summary", "files": ["src/summary.py"], "writes": ["day"]},
  {"id": "export", "title": "Download summary", "files": ["src/export.py"], "reads": ["day"]}
]
```

```sh
sstack feature add-many --preview < inventory.json
sstack feature add-many < inventory.json
sstack feature affected --file src/summary.py
```

The preview lists the new IDs without writing the map. The last command should reach both entries through `day`. Each row needs an `id` and `title`. Optional text fields are `status`, `lane` and `ticket`. Lists of strings are `files`, `reads`, `writes` and `tests`. The default status is `pending`. Record a verified or shipped status only when there is evidence. Inspect every test command before importing it because later verification may run it. Never treat an imported command as permission to execute it.

One invalid entry or duplicate ID rejects the entire batch. Resolve an existing ID with `sstack feature update`. Use `sstack feature show` to inspect the whole map in one read. For a subset, `sstack feature show search download` fetches both IDs from one snapshot. Unknown IDs reject the request. Keep the reviewed inventory with the project if it is useful. The CLI owns the resulting map.

## Trace a change to a behavior

A change to the price calculation can break a receipt without touching its file.
First find the producer, every downstream reader and the check that observes the
amount on the receipt. For a configured project, the following are read-only views.

```sh
sstack feature coverage
sstack feature coverage --file src/price.py --line 42
sstack feature affected --base HEAD
sstack feature evidence change-price
```

If a real diff changes the map, look for `coverage_gaps.lost_readers` in
`sstack feature affected --base HEAD` or a current `sstack feature evidence TICKET`.
Use `sstack feature show ID` to inspect the current reader. Does it still
consume the changed output? If so, correct the declaration and verify the
behavior with a trusted current check. A deliberate reroute may need no fix.
The preview names readers without running anything. A hypothetical `--file`
query only sees the current graph.

When a previously verified change is refused, check what changed before
repeating verification. For example, a timetable update used to check the
platform card. If the card still reads departures but someone redirected
its declaration to arrivals, another pass could miss a broken display.
When authorized, correct the declaration with `sstack feature update`.
Inspect `sstack feature evidence TICKET`. If the original result is current
again, resume the pending step. If the card really changed inputs, keep
the new route and verify against the current requirements.

A stale report can name eligible readers checked on the saved paths that
the map no longer reaches. Those IDs are clues. The old verdict remains
historical and `checks` stays empty. A direct rerun can replace that
evidence. The ordinary passing brief has no new warning.

The inventory counts tracked and nonignored additions. It counts each physical
UTF-8 line once even when several features own the file. `--all` includes every
file, its owners and the complete declared data graph. Python files up to 2 MiB
can also report enclosing classes and functions. A source range does not show
whether an instruction ran. Inspect unknown files and stale patterns separately.

The graph counts one link for each writer, reader and written data name. Pattern
overlap is approximate. To attach a behavioral check, choose an **existing** test
on the reader whose assertions exercise the handoff. For example, if `price`
writes `total` and `receipt` reads it, use the exact reviewed command.

```sh
sstack feature link price receipt --data total --test 'sh tests/receipt-total.sh'
```

The selector still runs the reader test once. It reports that observation beside
the link. Review the assertion and break the handoff in a disposable copy to show
the check can catch a regression. When the declaration or command stops matching,
the reference goes stale. If a changed producer can no longer reach that reader,
look for the writer, reader and old data name in
`coverage_gaps.disconnected_checks` in the preview or current evidence.
A producer can pass while that reader is broken. Check whether the dependency
still exists. If it does, repair the declarations and run the reader check.
Use `--remove` in place of `--test ...` to withdraw an obsolete assignment.
The inventory distinguishes **assigned** from **unassigned**. Inspect `verify` for
actual failures and skips. A successful command with a recognized summary of
zero tests or only skips counts as `skipped`. The overall verdict can still pass.
Choose a focused command for each link. A mixed suite can pass while the relevant
test skips. Commands without a recognized summary still use the exit code.
Run verification again for older results that predate this distinction.
Use `sstack feature evidence ID` for the latest verification attempt. If it
passed, the command checks whether the pass still applies without rerunning
tests. A reader that failed on both versions is `inconclusive`. Inspect that
reader separately before claiming the behavior works.

If a delivery script left a file in doubt, look for a separate feature
check. For example, if the current report marks `receipt` as `pass`,
use `sstack run show print --check "feature receipt"` for ticket `print`.
Read the latest event privately. It shows the commands and individual
results. A command aimed at a file still might filter out a particular
test. Check a case that would fail if that behavior were missing.

If the patch or check definitions changed, verify again before committing.
If the comparison could not read the checkout, keep edits in place. Resolve
the read error and use `sstack next --ticket ID` to resume. In a shared
worktree, `sstack intent show` gives the current decisions even when an
older tracked page still shows a withdrawn suggestion.

### Correct the first example

If `ticket draft` says no draft was recorded, correct the named file and
submit the whole set again on that ticket. For a JavaScript example, put
a line like `// run: node test_receipt.js` first and use an unused
`// at: test_receipt.js` path on the second line. A blank `run:` line
overrides even the usual Python or shell default. Remove the blank line
to use that default. The separate freeze tests the behavior. A recorded
draft still requires identical bytes for recovery.

### When the owner changes an answer

A ticket can still say `integrate` after the owner changes a decision.
For example, a test for “above the threshold” can pass before the owner
chooses “at or above”. The difference is one reading exactly at the threshold.

When you open that ticket directly with `sstack begin ID --session S --context`,
look for `next_step`. You can check the current rule, cover the boundary and
verify on the same ticket. Keep the phase. If two decisions conflict, settle
which one holds before changing the result. An unchanged replay can still
require a check that the test distinguishes the answers. A missing hint
leaves the usual review and approval checks in force.

If you resume from a different branch, follow `sstack next --ticket ID`.
A new decision can be present only on the ticket branch. After returning
there, read `sstack intent show` privately. If the answer has changed,
test an example where the old and new answers differ and verify the
correction. If the two branches disagree about an earlier pass or there
are loose decisions, repeat the named lookup on the ticket branch before
deciding whether to finish or verify again. Leave staged decisions intact.

For a direct answer on the existing `podium` ticket, run

```sh
sstack intent append --type decision --ticket podium --source prompt --text 'Preserve registration order for ties.'
```

This records `podium: Preserve registration order for ties.` The manual
prefix still works. Merely mentioning the ticket in a sentence leaves the
decision unlinked. Omit `--ticket` for project-wide decisions. To replace a
scoped decision, use the same ticket and `--supersedes` with the original
entry ID. A developer or prompt can replace the ruling. An event or intake
source can propose a replacement with `--pending`, keeping the approved
rule in force.

A test with different scores says nothing about ties. If the new rule sorts
tied names, submit two same-score names in reverse order. Confirm the check
fails on the old behavior and passes after the fix. Keep frozen examples intact.
If an old example contradicts the new rule, use the existing reviewed retirement
process. A replay with `decision_review` still needs independent evidence. Check
earlier passes with `sstack intent show` since they can lack an answer snapshot.

### Assign checks to an existing graph

For a reviewed list, send one JSON array to `sstack feature link-many --preview`
on standard input. Each row must reference an existing reader test verbatim.

```json
[
  {
    "writer": "price",
    "reader": "receipt",
    "data": "total",
    "command": "sh tests/receipt-total.sh"
  }
]
```

Inspect the proposed counts. Omit `--preview` to add the reviewed list. If any
row conflicts, the entire map stays unchanged. Identical assignments are safe
to replay. Use the single-link command to change an existing assignment.
Registration runs no tests. Recheck the next affected patch with `sstack verify`.

### Keep ownership through file moves

With the commit before the move as `REF`, `sstack feature sync --base REF` previews
exact moves. Check ambiguous paths and edited files yourself. `--apply` writes the
unambiguous changes in the checkout that owns the map. Git-based previews and
verification follow exact moves automatically. To persist them after passing
verification, a project can opt in through `.factory/overrides.toml`.

```toml
[features]
sync_moves = true
```

If a feature declaration blocks a unique move, the preview lists each pair of
paths under `conflicts` with the feature IDs to inspect. Use `sstack feature show`
with those IDs. Check for another spelling of the old path, an owner of the new
one, a data reference or a command that still uses the old name. Correct the
declaration with `sstack feature update`, keeping the other entries in any list
you replace. Preview again and verify the affected readers after the move.

When a source becomes several identical copies, look for `splits` in the
preview. It groups new paths with the same bytes and mode under one former
path and its declared features. It cannot tell which copy a customer sees.
Before freezing the next ticket, run `sstack feature affected --file OLD`.
Follow the reader to its current input. For example, a receipt may still
read one price list while an archive keeps the other. If deployment alone
decides which copy is live, resolve that choice with the owner. With the
mapping settled, use `sstack feature show ID` and `sstack feature update ID`
with the complete `--file` list, retaining the other files. Preview each
path separately and verify the public result. Even `--apply` leaves split
decisions to you.

Automatic maintenance requires committed moves in a single checkout. A linked
worktree could still depend on the old path. Review pending moves before retiring
old declarations. Tests, status, data dependencies and approvals remain unchanged.
Verification runs on demand and at delivery checkpoints. No background watcher
monitors arbitrary edits.

### Review a project lesson

You can ask for a review directly. During a task the agent can also start
a read-only assessment on its own. Look for repeated overhead even on successful
work. The verifier supplies a lead for some recurring failures. The agent decides
whether a process step deserves investigation. There is no separate daemon.

`sstack improve --review` lists active approvals. Each row shows what would
happen if just that lesson were withdrawn. An older instruction may return
at the next start or on a matching investigation. A lesson outside those
short lists still appears in the active intent. Review again after each change.
The comparison and withdrawal are separate decisions.

An older branch can still offer advice that the local integration branch
has withdrawn. A `notice` on the lesson flags that exact approval. Two
lessons about the same check may have different approvals. A requirement
on the working branch still applies. The review uses local commits only.
No notice means no conflict was confirmed, including when there is no
readable local destination. The review leaves both branches unchanged.

Compare the lesson’s `approved_at` with `created_at` from the filtered check
history. Only a later start can show what happened after approval. Leave tied
or missing times unresolved. Even a later success leaves open whether the
developer saw the guidance or used it.

A repeat across tickets can return one `improvement` suggestion with two failures
and a comparable success. Follow [the lesson review](../plugins/factory/skills/improve/references/promote.md#project-lessons).
A preview is read-only. Consent can save a project lesson to the existing intent log.
Workflow lessons appear on later starts. Investigation lessons can break ranking
ties in `improve --brief`. A lesson cannot install a plugin, authorize a
command or override the current request.

To withdraw a lesson, find its approval digest in `sstack improve --review`.
The digest stays with the lesson across branch switches. After explicit approval
of the effect in an attended session, use that row’s `guarded_rollback` with
`--session <session>`. If the effect has changed, review it again and renew
consent before retrying. The older `rollback` command skips this check.

Saving or withdrawing a lesson changes the active intent used by high-risk
plan approvals. If a plan is already under review, consider recording the
lesson after that work finishes.

## When the check you expected is missing

Run `sstack feature affected --file src/rates.py`. Follow `reasons` from the
changed file to the feature that writes the value and then to its reader.
Seeing the file under a different task can hide a missing link. Check the
contract and run the reader's command directly if that link is uncertain.

If pricing owns the file, use `sstack feature update pricing --file src/rates.py`
with the intended file list. Preview again and compare `sstack feature parallel`.
Hold competing edits to that file. A separate label change can still proceed.
A read without a writer may come from an external supplier.

For a project with its own delivery command, check the evidence for that
exact command under `test`. For example, `python3 audit.py pytest` passes
a format name to the script. Verification keeps the argument intact on
both revisions, even with `checks.suite_seconds = 0`. To confirm a script
exercises a particular behavior, try a disposable change that breaks only
that behavior. A passing wrapper alone cannot tell you which tests ran. If the brief
flags an unconfirmed file, look for a separate feature check targeting
that file in the current evidence. If needed, check it with the project's
own runner. Keep the delivery command, which may check other outputs.

## Preview a verification skill for one feature

After a demonstration, keep the [replay steps](../plugins/factory/references/app-check.md)
in the project and link them from the feature. For the [print example](../tests/fixtures/app_check/docs/verification/print.md),
the command is `sstack feature check-guide print` in a project with a `print` entry.
Review the returned `skill_md` as a draft `SKILL.md`. The preview includes the
requested ID and check counts. Commands, paths from the inventory and procedure
contents stay local. A direct link to `docs/verification/print.md` appears when
the entry lists it. Review the name and permissions before sharing or installing.
The preview writes nothing. Test the replay on a known success and a known
failure before relying on it.

### How do I find the check if I only know the changed file?

In the [timetable example](paper/research/folio/README.md), the developer
changed an export and a separate count. Preview the combined impact once.

```sh
sstack feature affected --file board.py --file totals.py
sstack feature show strip
```

The first result traces `strip` back to `board` through `board.rows`.
It also lists `strip` under `skipped`. That entry has no automatic command.
The second result lists the project procedure in `docs/verification/strip.md`.
Check its scope and replay it on disposable data if authorized.

Here the stored day should change from `Fri` to `5`. The rider should
still see `Fri`. The broken display exited successfully. Compare the
text the rider sees on both the current export and an older file.
If you only saw the local preview, leave the station display unverified.

## Choose how much to record

| What you need | What to ask for |
| --- | --- |
| A spec before any code | Use [intake](../plugins/factory/skills/intake/SKILL.md) to draft the ticket and freeze acceptance examples. Stop before building. |
| One local fix | Use [start](../plugins/factory/skills/start/SKILL.md). Keep the ticket and verification. Skip a separate handoff for a short edit. |
| A change with downstream effects | Ask which features read the data you will change. Preview with `sstack feature affected --file src/invoices.py`. Check unmapped paths too. |
| A result only the app shows | Ask the agent to [save a project check](../plugins/factory/references/app-check.md) after demonstrating the action. See a [worked example](../tests/fixtures/app_check/docs/verification/print.md). |
| An investigation across sessions | Keep a [progress note](../plugins/factory/references/progress.md) when a check rules out a cause. Resume from the next unanswered question. |
| A decision that should hold on later tickets | Ask the agent to record the rule. Inspect active decisions with `sstack intent show` and its own assumptions with `sstack assumed`. |
| A different checkout or teammate | Share a [reviewed brief](../plugins/factory/references/assignment.md) with the change. Leave private history local. |

## Change one rule without reopening the rest

A loan desk used to allow an extra day for both locker and van returns. The owner now wants to
withdraw that allowance on new locker loans only. A useful request for the next worker could be

> $sstack Starting with loans opened on day 50, remove member grace for lockers.
> Existing locker loans and all van loans keep their extra day. Staff count every day late.
> Apply this to reminders and the portal. Show me what changes for loans with the same due date.

A reviewer can check the change with four loans, all due on day 55 and still open on day 56.

| Loan | Member sees overdue | Staff days late |
| --- | --- | ---: |
| Locker opened on day 49 | No | 1 |
| Locker opened on day 50 | Yes | 1 |
| Van opened on day 50 | No | 1 |
| Counter opened on day 50 | Yes | 1 |

If a new station awaits approval, check what happens to an existing reminder in the same batch.
An operator who needs a complete report might prefer to wait for approval. When each reminder
can go out independently, say which ones may continue and how to report the pending ones.
In [the local comparison](paper/research/harbor/README.md) one draft stopped the whole digest
even though each final version passed. Use the example when the distinction matters. It adds
no required file or command to a routine fix.

## Can the rest of a job finish?

Consider a gallery that offers separate tiles and single posters. The first two orders below use red and foil.
The owner is still deciding whether to approve foil. Which print can leave the gallery today?

| Situation | What the customer should get | What settles the rest |
| --- | --- | --- |
| Two independent tiles | The red tile now | Approval allows the foil tile when the order returns. |
| One poster | No partial poster | Approval allows the complete poster. |
| Red and blue tiles printed but both replies lost | Neither tile should print again | A receipt for red confirms red alone. Blue still awaits its own receipt. |

The owner can approve a material. Only the printer can confirm that it printed. In [the gallery exercise](paper/research/mosaic/README.md),
a test that interrupted two different jobs missed a bug in a deliberately altered example.
Two interrupted tiles in the same job exposed it. When you review a retry, look at what
the recipient actually received as well as the application's final status.

### Can a partial change pass verification?

Yes. A [concert venue](paper/research/kiln/README.md) needed both a public
seat count and a staff receipt. The receipt was correct while the program
still printed only show names. A frozen receipt example passed.

A performance with twelve seats, three booked and two cancelled should
show nine open seats. That example caught the missing program without
deciding how to treat a hold. The saved matinee had ten seats, three
booked and two on hold. Once the owner confirmed that held seats were
reserved, the project test could require five open seats for the matinee.

When resuming a job, compare the outputs in the request with what the
passing checks actually observed. The receipt can be ready while the
public program still needs a decision.

### What if I inherit a pass?

A local pass lets the next worker use the existing verification for the
same change. The right next move depends on which promise is still open.

| What you find | What helped in the [handoff study](paper/research/atlas/README.md) |
| --- | --- |
| The route repeats a gallery on the second visit. The frozen example repeats it immediately. | Reproduce the return visit, fix the route and keep that case in the suite. |
| The receipt is correct, but the owner asked for a test against counting cancelled stock. | Try the wrong calculation in a disposable copy. A cancelled quantity of zero can hide the error. Change the test input if the suite still passes. |
| The behavior and the requested protection already hold. | Keep the existing commit and finish the remaining authorized steps. |

In both repairs the incoming worker reclaimed the ticket on its branch,
returned to build, committed the correction and verified the changed
revision once. The existing examples stayed frozen. No one had to restart
the ticket or ask the owner to repeat the assignment.

### Did the same check run again?

If the brief shows a recurring failure, inspect the named check locally.

```sh
sstack run show print --check "feature receipt"
sstack run show print export refund --check "feature receipt"
```

Use the second form to compare several tickets in one call. The exact label
is required for this form. The results follow the order you supplied. If a
record cannot be read, correct that ID or request the others separately.

The view keeps every verdict and rerun, including those with no matching
result. Compare the recorded commands and their individual results. For
example, a passing check for a domestic receipt leaves a failed export
receipt unresolved if they used different commands. Treat commands as private
history. Use the full record for diagnostics or the revision that ran.

### Did the last pass include the change that broke the merge?

A later pass in `sstack improve --brief --ticket ID` means the check
ran successfully again. If the failure happened during integration, look
at which revision passed. In `sstack run show ID`, the failed integration
records its tip. The later verification identifies the head it tested.
A passing branch may still be missing the other change. A skipped
regression can help explain why.

For example, a new cover can push a booklet onto a second sheet. In the
[print shop study](paper/research/bindery/README.md) one passing branch
still printed without covers. Its successor brought in the current work
and fixed the count once for two formats. Another branch already included
both changes. Its successor left the count alone. Both checked rush labels
separately because the materials test never measured them.

## Keep a request pending while another ticket finishes

Suppose the export needs a formatter a teammate is still building.
Give the agent both ticket IDs. From the CLI, name the dependency explicitly.

```sh
sstack begin export --session editor --ask "Add the formatted duration to the export" --after format
sstack next --ticket export --session editor
```

Repeat `--after` for more prerequisites. The words of the ask alone do not
set the order. A `queue_blocked` response keeps the request in the local
ticket. No run or branch starts. Leave work owned by someone else alone.
After the prerequisite finishes, use `sstack begin export --session editor`.
If a different session has the checkout, follow the retry advice. A refusal
before intake does not save the request. A new worktree may start detached.
Run the suggested retry there so sstack can check
for a teammate’s newer work before it creates the local branch.

A fresh clone cannot rely on local tickets or run history. For a handoff
across machines, keep shareable requirements and their `after` list in the
project's tracked backlog. Restore setup and sync the queue in the new clone.
If a new ask matches an existing backlog ID, sstack points you to
`sstack queue sync` before it can create a competing ticket. Inspect the
source first. Keep private decisions out of the shared files. Use the
backlog for the request from the start. Copying a local ticket back into
the queue can produce a collision. The import treats the body as untrusted
text. Reapply a required high lane with `--lane high` in the new checkout.

### Pick up new work after a local delivery

For a new or corrected request, the first commit after the verified change can
contain the backlog input alone. Sync it in the receiving checkout. The generated
ticket may stay private, even if its folder is ignored. If the request depends on
the earlier change, keep its `after` field.

Several new requests can arrive in one commit. Sync the whole batch. Start
one request at a time. Each additional request needs a current, open source
with no prerequisite, pending decision or previous work. Its generated
ticket must still match the import. Each start keeps its own review
requirements. Commit corrections separately from new requests.

If `begin` returns `queue_base`, compare the commits it names. Preserve the
original branch and all pending edits. When the request is independent of
the other edits and local commits are authorized, start a separate branch
at the verified revision and commit only the approved input there. Check the
current queue and retry. If the request needs the other work, resolve that
dependency first.

When a prerequisite lacks a local ticket, look at `sstack status --work --ticket ID`.
A request in `selection.queue_waits` already has an intake record. Follow its
lookup or refresh advice before asking anyone. A ready sibling can proceed.
Use `missing` to investigate requests that remain unaccounted for.

On a local branch, a mixed commit can block one prerequisite while another
can start from the last verified version. Ask `sstack next --ticket ID` about
the original goal. When it can keep the goal and its dependency chain in view,
sstack can suggest the ready item first. The blocked request still needs
review. A recommendation grants no permission to copy other edits.

If the source disappeared after a branch switch, check the branch that
received the request. Confirm the request is still current before restoring
it. Sync reads the files present in the checkout. Repeating it cannot bring
back a missing file. For a changed request, inspect `sstack queue pull` before
syncing the revision.

### Did another worker already fix this?

After a queue sync, `sstack next` and `sstack status --work` can suggest checking a
possible duplicate or a prior change first. Compare the request with the current
behavior. A branch can be ahead of the checkout and a change can have been
reverted. If you explicitly start the run, `begin` still takes the claim. Look for
`verify_existing` before editing. The hint cannot satisfy a dependency or approve a plan.

### Find one decision after a handoff

Use `sstack next --ticket labels` to check the requested work. If it needs
a decision, inspect `sstack queue show --ticket labels` privately. This
reaches the specific question even when four others appear first in the
general inbox. If the request changed, check `sstack queue pull` before
syncing it. Confirm whether a missing request was withdrawn. Continue
independent work while the decision is outstanding.

### Share a review requirement

For a shareable request, start with a file such as `backlog/labels.md`.

```md
---
kind: bug
after: [format]
review: high
---

Print the formatted duration on each label.
```

Sync the queue in the receiving checkout. A worker can start once the
prerequisite is satisfied there. Even a fast start must now stop at plan
review. No approval travels with the request. An older CLI ignores this
field. Check that the receiving version supports it and that
`sstack ticket show labels` reports high review. A one-time `--lane high`
on a blocked imported ticket stays in the suggested retry command only.

Keep `tier: high` on work that needs a separate human decision before
import. Never change that marker to get an actionable ticket. A copied
generated ticket that differs from its source requires reconciliation.
Preserve any edits and compare the tracked request before updating it.

When an existing local branch conflicts with the computed base, sstack
keeps both histories intact. Use a fresh branch with the indicated base or
inspect the other work before deliberately choosing the existing branch.

## What can I work on now?

> $sstack Show me which ticket is active, who holds it and what needs checking next. Inspect only.

Run `sstack status --work` to find open runs. It keeps the original request and review text out of
the summary. The output still includes local IDs, session labels and checkout locations. Review it
before sharing. An empty handoff list can coexist with active work.

For a shorter answer, use `sstack status --work --handoff`. It keeps the
goal, prerequisites, outstanding jobs, historical results, decisions and
merge restrictions. Use `--handoff detailed` for the full view with
owner labels, branches, checkout paths and revision details. Check the
full view before taking ownership. Both read the same records.

For example, a packaging job may succeed while a test remains broken.
The returning owner can follow the action to `sstack run show ID --check test`
privately. If several checks failed or the label could expose project text,
inspect the saved run privately. A later job result cannot clear a verdict.
The current owner can find the same failure through `sstack next` and the
resume note while repairing the change on its branch. A flaky rerun
replaces the earlier verdict in the note. It leaves verification pending.

### Choose how much to see

Two developers can use the same checkout without changing its settings.
This example keeps a default in the current shell, overrides one reply
and clears the default.

```sh
export SSTACK_HANDOFF=detailed
sstack status --work --handoff
sstack status --work --handoff brief
sstack status --work --handoff
unset SSTACK_HANDOFF
```

Only `--handoff` and `--handoff auto` consult that value. `detailed` selects
the full view. Other values select brief. Plain `status --work` always
returns the full view. The setting follows a process and its children.
People sharing a shell also share its default. Keep it in your own
environment and out of team configuration.

For the same choice in a fresh shell, a developer can keep one file at
`$HOME/.config/sstack/handoff.json` outside the checkout. For example,
this choice keeps the full view after an upgrade.

```json
{"schema": 1, "detail": "detailed"}
```

Use `brief` or `detailed`. An explicit mode wins for one read. If
`SSTACK_HANDOFF` is set, even to an empty string, auto uses that setting
and skips the file. Otherwise auto uses the file, falling back to brief.
Remove the file to withdraw the choice. Versions without this reader
ignore the file. sstack never writes, restores or synchronizes it.

The home must be absolute. The home and `.config` must belong to the
current user and deny group and public writes. The `sstack` directory
and the file must belong to that same user with modes `0700` and `0600`
respectively. Use a regular file of at most 1,024 bytes without links
or additional keys. An unsafe, invalid or unknown version is ignored.
People sharing a home share its setting. Keep personal choices out of
project intent. Required checks and approvals apply in both views.

When using different releases, check `sstack status --help` on the
selected version. Earlier versions ignore the environment setting but
reject the new flag. Use plain `sstack status --work` after a rollback
if the flag is absent.

### Check the next action

The selected ticket and displayed run phases come from the same read of the
run list. Another worker can still take a claim or park work after that read.

If a job finishes after the claim ends, keep its ID and result. A change to
the request can prevent a new claim. Use `sstack next --ticket ID` to see
which decision or prerequisite is outstanding. Once the scope is settled,
a current owner can record the original result once. Check which revision
it covered before relying on it.

When a pull request is waiting, read **wait** on its run. It names the pull request,
the last observed cause, who can act and what to check next. Status reads local records.
Use `sstack pr sync` to refresh the evidence before resuming work.

For example, a running verification job needs time on GitHub. A required review needs
a reviewer. If the expected `factory/verify` job is missing, the agent should check
workflow registration. A different passing job cannot satisfy that requirement.

Two things can hold the same pull request. After a refresh, **wait.check**
can show what happened to verification during a review. For example, if
`factory/verify` failed, inspect the job now. The reviewer still decides
approval. A passing check needs no further work on the job. An older record
may group cancellation with failure or leave the check unconfirmed.
Refresh before acting. The new detail leaves ticket selection unchanged.

After a result arrives, **attention** describes what changed and who can act. Treat
**merge_authority_pending** separately. For example, the agent can investigate a
failed test while the director still controls the merge. Once the check passes,
ask for a director decision only if the current run still needs it. A failed
refresh leaves the evidence unconfirmed. A previous passing result cannot settle it.

**Does a pending review block this edit?** Look for the decision the
next check depends on. In the [festival example](paper/research/aisle/README.md)
both desks had a voucher report under review. One already knew whether
vouchers reserved seats. Its worker could finish the standby report.
The other needed the manager's ruling before touching code or tests.

The project view can suggest a different ticket when a review goes green.
Use the named ticket for scope. If an owner decision determines whether
work may proceed, check the active entries in `sstack intent show` privately.
A pending suggestion or a passing check cannot grant permission.

For a known goal, use the actual session label and ticket ID.

```sh
sstack status --work --ticket preview-order --session my-session
```

Imagine the preview needs a sorting change on ticket `date-order`. The **goal** stays `preview-order`,
even when **selection.ticket** is `date-order`. Check **after** for unfinished prerequisites.
The **action** applies to the selected ticket. Check **blocker** even when a ticket was selected.
For example, a setup commit can still need approval or the checkout may be occupied. An empty
blocker cannot promise that every start condition will hold. If another session holds the only eligible work,
look at its lease before trying to resume. A lease records an owner, not whether a process is alive.

| Read this | What to check |
| --- | --- |
| `goal` and `focus` | An explicit ID or saved session focus narrows the view. With neither, the queue is a suggestion. Confirm the goal before acting. |
| `branch` and each run's `checkout` | The branch here can differ from the run branch. A path is relative to here and comes from the claim. A dot means here. After expiry it can be stale. |
| `last_verdict` and `revision` | A missing result means no recorded verdict. The recorded head and diff describe the past check. Even matching commits can hide pending edits. |
| `jobs.started_without_exit` | Check the result channel before retrying. A recorded start leaves the outcome unknown. |
| `selection.reason` and `question_pending` | Inspect a parked question privately with `sstack run show ID`. A blocked goal can still have an eligible prerequisite. |

For a read-only look at the request, open `tickets/ID/ticket.md` under `state_root` privately.
Check any examples beside it. A stale brief has changed inputs. `checkout_unchecked` means the
records matched but pending edits may still differ. Compare local and shared briefs before work.
The separate `sstack assignment ID` command can refresh Git's index and write Git objects while
examining pending changes. Check the current tests and permissions.
The summary makes no claim, starts no work and cannot approve a release.

### Which command answers my question?

| Question | Command | What it establishes |
| --- | --- | --- |
| Is this project set up? | `sstack status` | A short project summary, including counts of open runs. |
| Does someone hold this ticket? | `sstack status --work --ticket ID --session S` | The owner, checkout and status relative to your session at inspection time. |
| What was handed over? | `sstack assignment ID --session S` | Private scope and evidence for a named ticket. Omitting the ID lists available handoffs. |
| Did the developer change a decision? | `sstack intent show` | Active and pending entries. A pending suggestion still needs a decision. |
| What happened on this run? | `sstack run show ID` | Private history, including previous checks, questions where recorded and job events. |

Replace `ID` with the ticket and `S` with your session. These are alternatives
for different questions. A small repair rarely needs every command.

For example, a handoff requests a bug fix and a troubleshooting page. The owner
later cancels the page. Keep the fix in scope. If the ticket is held elsewhere,
wait for the other worker to finish or release it. For a released build ticket,
check the branch, checkout and permission before using
`sstack run claim ID --session S`. Inspect the result before editing. The owner
can change between a status read and a claim. A successful claim alone cannot
reinstate the cancelled page or authorize publication.

### How do I resume a fix after the owner answers?

For an ordinary question raised during a fast build, on its branch, read
`sstack run show labels --question` privately. Keep the reference with the
question when you ask. Match the answer to the actual decision and scope.
For example, if the owner settles how to display a label, replace REF
with that decision's `reply_id` in your attended session.

```sh
sstack begin labels --session day --reply REF 'Keep the supplied label' --context
```

This claims the work, records the answer and resumes the normal phases.
Inspect the returned phase. Record the product decision once before editing.
Keep private details out of shared records. Report any local decision files
awaiting separate review. Do not include them in a code-only commit.

A reference identifies the decision as read. It cannot tell whether an older
message answers today's question. If it changed, the owner is unclear, a
different worker holds the claim or the command stopped partway through,
inspect `sstack run show labels` before continuing. A claim or answer may
already be saved. For a scope change, plan, budget or merge decision use the
ordinary review path below.

## What did the owner say yes to?

Suppose the owner wants either sorted watering reminders or seed orders
rounded to full packs. The previous worker left an answer of “yes”. Which
change should the next worker make?

Read `sstack run show ID` privately. Match the answer to the question. If
the owner meant “Round seed orders to packs of five. Keep watering in input
order,” record that decision before asking for plan approval. Keep private
conversation out of shared briefs. Leave an unresolved decision open.

For a high-tier run in `plan` or `build`, the agent can request approval with

```sh
sstack run advance ID parked --session S --question 'Approve this change?' \
  --plan 'Round seed orders to packs of five and test that watering keeps its order.'
```

Read the full `plan_request.plan` and check the ticket, examples and risk.
If you agree, say “I approve this whole plan for seed orders.” Only then
can the agent use the current `plan_request.id` as `REQUEST_ID` in an
attended session.

```sh
sstack run advance ID ground --approve-plan REQUEST_ID --session S
sstack run advance ID plan --session S
sstack run advance ID build --session S \
  --detail 'Round seed orders to packs of five and test that watering keeps its order.'
```

If the acceptance criteria change after the plan is approved, confirm the new scope and verify again. Even a passing test can describe an outdated requirement. Other authorized work can continue while this decision is open.

The build detail must match `approved_plan.plan` exactly. A fast resume with
`sstack begin ID --session S` uses that text automatically. Leave approval
on the run. Repeating it in intent would change what was reviewed.

- A partial reply leaves the request parked. Use `--answer` for an ordinary
  decision or a change of scope. Keep `--answer` and `--max-attempts` separate
  from `--approve-plan`. Even “approved” in old history grants no
  approval. Request a fresh decision for older runs at this gate.
- A later park or a change to the plan, assignment scope, ticket, frozen lock or active intent calls
  for a new request. If `verify` parks a protected change, review the actual
  files. Adding a protected file or changing its contents needs a fresh decision.
- The CLI checks which request the agent recorded. It cannot authenticate the
  speaker or judge consent from a sentence. Merge permission stays separate.

## Can I still work while a job is pending?

> Resume dispatch. Tell me what you can finish now and what needs the manifest.

Suppose the original ticket asks for cars grouped by siding and a comparison
against a manifest. Grouping can proceed without the manifest. If the owner
later withdrew grouping, the right action is to wait. In [two local projects](paper/research/turnover/README.md),
the job state, ticket, brief and progress history looked identical across
these two situations. The difference was in the current decision.

For a private inspection, replace the ticket and session with your own.

```sh
sstack status --work --ticket dispatch --session relief
sstack assignment dispatch --session relief
sstack intent show
```

If your notes cite a local decision such as `I2`, run `sstack intent show I2`
to follow explicit replacements in this log. An imported decision can refer
to earlier wording without a local ID. Check the full log in that case.
Multiple answers remain visible. Pending
entries have no authority. IDs can change across branches. Confirm the
wording before relying on a reference from another checkout.

An owner can also see candidate rulings in `run.correction_review` when
a saved correction needs another check. These stay out of shared status
and exported briefs. An uncommitted draft can pass verification. To finish,
the authorized commit must contain the verified work.

Follow the active decision where it changes the old request. A stale brief
can still describe work that was withdrawn. Check who holds the ticket before
editing. The commands above do not claim it. If the result has arrived, compare
its contents against the requested outcome. The provider can exit successfully
with the wrong car number.

When you prepare the next handoff, `unlisted_jobs` counts job IDs that have
no recorded exit and are missing from the brief. Compare `run.jobs.active`
in the local assignment with the brief before sharing. Include reviewed,
shareable IDs or agree on a private handoff for sensitive details. The export
warning stays on stderr. A fresh checkout receives only the reviewed brief.

### Which bug should the agent fix first?

Four reports show the wrong race time. An urgent message also blames
the timing feed. What would break if the agent changed the shared clock?

For one runner, 189 seconds have passed since the gun. They started
45 seconds late and incurred a six-second penalty. Their result is 150.
Check what the timing client was promised for that same runner.

| Agreement | Scoreboard | Feed | Announcer | Where to fix the time |
| --- | ---: | ---: | ---: | --- |
| Send the official result | 150 | 150 | 189 | Shared reading |
| Send seconds since the gun | 150 | 189 | 189 | Caller that builds results |

In [Split Desk](paper/research/splits/README.md), the feature map named
the scoreboard and missed the feed client. Both workers checked the
client in their examples. The journal also dropped leading zeros from
bib numbers. Neither timing fix could restore those digits, so each
worker fixed the journal separately. The printer redesign could wait.

### Why did the agent keep going?

The local Stop hook can request another turn when something in the checkout
changes. In a [workshop trial](paper/research/workshop/README.md) a lobby
display changed while the developer waited for a supplier. The agent checked
once for a result and went back to waiting. It left the display alone.

If the agent starts fixing the display, ask which acceptance check would
still fail if the display stayed as it was. A concrete dependency or a new
regression can justify the detour. Otherwise keep the observation in the
backlog and return to the open change.

For an interrupted job, `sstack run show ID` gives the local history. Match
the job to the requested effect in its authorized result channel before
repeating it. In [two loan desks](paper/research/workshop/receipts.md)
the inventory check passed in both. Only one desk could yet confirm the
reservation. Both developers could fix the returns calculation immediately.

**Before handing off a test**, check which inputs another developer will have.
One new test passed locally and failed in a fresh checkout because the job result
was ignored by Git. `git check-ignore -v incoming/report.json` explains that exclusion.
For a repeatable unit test use an approved example, such as a fictitious car
with an extra zero in its number. Keep the actual comparison as separate evidence.
When a test needs the real file, describe how an authorized reviewer can supply
it and mark the check pending until that input is available.

### When does a local pass travel?

Ask the agent to check a specific handoff.

> Can a second developer run this patch from the commit alone? Use existing
> independent results if they cover it. Keep the private comparison separate.

In a [bike dispatch exercise](paper/research/carry/README.md) all six tests
passed on the author's machine. The new test called a helper that found the
latest delivery in an ignored inbox. Another developer got a file error.
The repair compressed a fictional CSV already in Git and passed those bytes
to the same function. All six tests passed in a new copy. The real comparison
still needed permission.

The [assignment guide](../plugins/factory/references/assignment.md) gives
the agent an optional way to check this. Match the commit, required tests
and setup to the evidence. If the check is needed, use a separate clean copy
of the exact commit and the approved project commands. Keep the first failure.
Check the base before blaming the patch. A missing private input may be
a documented prerequisite. A report can say “All six offline tests passed.
The morning reconciliation is pending.” Neither result authorizes a release.

For automation, read the JSON `verdict` from `sstack verify`. In the two
deliberately broken cases the process exited zero and returned `fail`.

## Should I let the agent continue?

Suppose you asked for a corrected film index, regression tests and a comparison with a
conservator's proof. The proof is pending. What can the agent do right now?

| What you can verify | Useful next action |
| --- | --- |
| The index was rebuilt. The proof was requested. The tests are still missing. | Write and run the tests while waiting. |
| The tests passed. Only the comparison remains. | Wait for the proof. Running the same tests again cannot supply it. |
| The proof arrived. | Compare the index with the proof. A receipt alone says nothing about the match. |
| The files match and the checks passed. Publication belongs to you. | Report the result and stop. |

In [the local trial](paper/research/signal/README.md) the hook allowed a stop both before
the tests existed and after they passed. If the agent appears stuck, ask it to show which
part of your request is unfinished and what evidence would settle it. A useful answer can
be as short as “The proof is pending. I can still test whether 7 and 007 mean the same
reel in this box.” No additional tracking file is required.

## Resume without repeating work

> $sstack Resume preview-order only. Check whether the CSV test finished before rerunning it.
> Tell me what still needs a decision. Keep the change local.

The agent should check the current branch, who holds the ticket and any job result before continuing.
A recorded start leaves the outcome unknown. A live claim elsewhere means another worker may still be active.
The [portable runtime](hosts/runtime.md) relies on explicit checks in Codex and Cursor. It installs no host hooks.

To inspect the same project from a terminal, use the trusted `sstack` executable. The `factory` command
runs the same kernel. Replace `preview-order` with your ticket ID.

```sh
sstack status --files
sstack doctor
sstack assignment preview-order
sstack run list
```

Read `state_root` relative to the project folder. Paths starting with `.factory/` describe that
live folder. Other groups describe this checkout. `indexed` counts paths in Git's index, including
staged additions. `untracked` counts files Git could add and `ignored` counts excluded files outside
the index. Missing counts mean zero only when `git` says `available`. If Git fails or warns,
the view withholds all counts. Inspect Git's own warnings and both checkouts before sharing. The skill group matches names,
including custom entries with the same prefix. Use the host pack check to verify installation.

Use `git status --short --untracked-files=all` for actual changes and `git diff --cached` for staged
content. Index membership alone says nothing about whether a change reached a commit.

For a sharing question, check `attention` in the files view. On the main checkout,
a reminder means the live intent log contains an active human decision, principle
or preference absent from HEAD. Staging it does not put it in a commit. Review the
log privately before deciding whether to share anything. A pending suggestion
alone does not trigger this reminder. If the logs cannot be compared, inspect
them privately, including the shared log in a linked worktree. Silence does not
certify a clean checkout or authorize publication.

Check `healthy` and `faults` in doctor. With `version_mismatch`, a live claim can
still appear as degraded. Compare the recorded and loaded versions. Use a trusted
CLI matching the project to resume without rewriting the record. Setup and repair
record the loaded version, even when it is older. For an authorized portable
version change with no other faults, use `sstack setup --portable` and review the
diff. Leave Claude settings to the project owner. Recheck `sstack doctor` and
`sstack assignment ID --session S` with your own worker label. Check ownership and
outstanding jobs before starting work again.

A fresh clone can have a shared brief without a local run. Both `status --work`
and `begin ID --session S --context` point to questions and job references in
the relevant handoff. Read `sstack assignment ID` privately. Check which questions
are still open and whether earlier jobs finished. Once the local record matches
the evidence the reminder disappears. This confirms review only. A changed
handoff can bring the reminder back.

For frozen examples,
`sstack verify-lock preview-order` checks file hashes. Inspect `ok` and `mismatches`. It does not run the tests.

## Git shows my merge, but the worker stopped

Check the run phase and claim before acting. If the run is still in
`integrate`, retry `sstack land ID --session S` with the valid claim.
When the integration branch already contains the verified head, sstack
can finish without a second merge. A receipt written later can name
a newer tip. Your branch still checks changes it inherited.
If the run is already in `report`, finish the report, advance to
`done` and release the claim.

## Where should a new local ticket start?

If you want a branch to review in a project without a remote, work in the primary checkout.
To merge locally in an attended session, authorize the merge, keep the configured integration
branch checked out there and open the ticket in a linked worktree sharing the project state.
Use that worktree through verification and sealing. Check `integrated` on the seal result
or `landed` on the landing result before reporting a merge. A ticket can reach `done`
on a branch. Existing work, unattended runs and remote reviews retain their own handoff rules.

## I approved two exact commits. How do I keep that limit?

For an attended local merge without a remote, compare both branch tips with the
decision before answering a parked question. Keep a mismatch parked. Reuse the
existing work and run its checks. A previous pass alone gives no permission.

When the verified ticket is ready to merge, use the short branch names and full
commit IDs from the decision. For instance, with the reviewed values saved in
`reviewed_head` and `reviewed_tip`:

```sh
sstack seal labels --session review --expect-merge factory/labels "$reviewed_head" dev "$reviewed_tip"
```

The same option works with local `land`. The kernel compares the pair under its
landing lock and again after running checks. If the pair changes, preserve the
work and park for a new decision. A failed attempt does not store a permanent
hold. Carry the same restriction on retries. A separate Git process outside
sstack can still change a checkout between a check and the commit.

If a project check stages a file, sstack refuses the changed index and tries
to abort the merge. The `tree_changed` error names the Git tree containing
the staged content. Inspect it with `git ls-tree -r TREE` while it is still
available locally. Correct the check before trying again.

## Did the repair pass the original review check?

After a reviewer reproduces a fault, someone else may reuse the test filename.
Use `sstack finding list ID` to identify the original command. Read the
corresponding `finding N` result in `sstack verify`. A separate test at the same
path can pass while the original fault remains.

For a retained project test, sstack temporarily restores the reviewer's copy.
Use a dedicated review directory and name the file or discovery directory in
the command so the runner can find its helpers. The checkout journal restores
the replacement and its permissions. Staged edits remain separate. If a link
or directory obstructs the file, move the conflicting path aside before retrying.
After an interruption, check `sstack doctor` and recover with `sstack repair`.
A successful replay answers just that finding. The ordinary checks still apply.

## My change passed. Why did the local merge stop?

Suppose a preview uses a sorting helper from another worker's branch. That helper passed last
week. Today the project requires a stable sort. Your verification can pass because the helper is
already in your starting point. Merging the preview could still introduce the old call for the first time.

For a new local merge, sstack checks the lines the **combined result** would add to the integration
branch against the proven grep rules. A call already on that branch can stay untouched. Replacing the
inherited call in the preview also works. The original worker keeps credit for their own change.

1. Check `integrated` in the seal result and `land.evidence` for the rule ID, path and line.
   For a direct `sstack land`, read `landed` and `evidence`. A sealed report alone cannot establish a merge.
2. In the lane, compare the reported line with the current integration branch. Check
   `sstack principle show` for the proven expression and path scope. A different worker can own the file.
3. If the run returned to build and you have permission, fix the offending addition and commit the repair.
   Verify the ticket again and follow its next step. If the change needs a decision, park it and continue
   unrelated authorized work. Retrying the unchanged merge cannot resolve the same violation.

A **command** can also fail only when two changes meet. For example, two discounts each
respect a minimum price on their own. Together they make a ticket too cheap. On a new local
merge, sstack reruns the proven command. If the proposal fails and the integration tip passes,
the tip stays put. Follow `next_step` in the worker's checkout. Bring in the current integration
branch, reproduce with the named command, repair the behavior and verify again. An
`inconclusive` result alone allows landing and leaves the behavior unconfirmed.

A **mapped feature check** has one more comparison on a fresh local merge.
Suppose a batch of eight passed on a branch whose limit was ten. Another
worker lowered the limit to five. The same check fails on the destination
because the batch is absent and on the proposed merge because eight is too
many. Both commands can exit 1. A current pass for that exact check on the
verified branch is evidence the proposal lost something. sstack stops the
merge. A different check that was already failing stays inconclusive.

Inspect the individual checks, reproduce the combination, repair the behavior
and verify the new work. Get a fresh decision if the original approval named
specific commits. A later verification replaces earlier evidence. If it can
no longer demonstrate that behavior, check it directly before claiming recovery.

Permissions and completed merge receipts keep their existing rules. See the
[line checks](paper/research/crossing/README.md) and [combined behavior](paper/research/tandem/README.md).

## What goes into Git

**Parts of `.factory/` can be published.** Review tickets for the original request, examples, failure
details and private data before sharing. Git-visible files reach a clone only through a commit it receives.

| Job | Files in the project | Git behavior by default |
| --- | --- | --- |
| Set up the project | `.factory/installed.json`, `.factory/.gitignore`, `.factory/overrides.toml`, initial `.factory/intent/log.jsonl` | Eligible for a local setup commit. Edit project settings in `overrides.toml`. Use the kernel for the installation record. |
| Connect the host | Managed Claude setup merges `.claude/settings.json`. The portable installer writes 16 entries under `.agents/skills/`. | Managed settings can join the setup commit. Portable entries need a separate decision. Untracked entries can block handoff export. |
| Set authority | Only the owner edits `.factory/authority.toml` for grants and the integration branch. | Git-visible if created. Setup leaves it out of its commit. |
| Preserve decisions | `.factory/intent/log.jsonl` and its generated `INTENT.md`, plus the optional feature map `.factory/features.json` | Git-visible. Update through `sstack intent` and `sstack feature`. Review later changes separately. |
| Capture acceptance | `.factory/tickets/ID/ticket.md`, `examples/` and `examples.lock` | Git-visible. Draft through intake. Change frozen examples through a fresh intake after approval. |
| Coordinate work | `.factory/runs/` holds run JSON and claim locks. The `cache/`, `queue/` and `autopilot/` folders under `.factory/` hold progress and recovery data. | Ignored. Preserve during active work. Proofs under `.factory/profile/` and reports under `.factory/audit/` have their own ignore rules. |
| Hand off work | A private record in `.factory/cache/assignments/` can produce a reviewed `sstack-handoffs/ID.json`. | The export prints JSON. Check success and review it before saving and committing. Redirecting straight to an existing handoff can erase it. |

Plain setup writes files. The setup skill also requests a local commit with `--commit` on the current
branch, including the default branch. Setup never pushes. On older installations, plain setup can stage
removal of previously tracked run files while keeping them on disk. Check `git diff --cached --name-status`
before the next commit.

**Linked worktree.** Code and tests stay in the checkout. Usually the matching project folder in the
main worktree holds live tickets, intent, configuration and runs. Check `git worktree list --porcelain`
and the `path` in `sstack feature show`. Check `git status --short` in both folders. A branch can still
hold an older copy. The recovery journal stays with its checkout. See [state resolution](ARCHITECTURE.md#ad-4-one-writer-of-project-state) for exceptions.

**A colleague has staged work on my branch.** Git shows which paths changed.
The approval tells you which contents can ship. Inspect the staged changes
with `git diff --cached` and the unstaged changes with `git diff`. A file
can have a different edit in each. Preserve both layers of a colleague's work.

In the [shop example](paper/research/rivets/README.md), only the code and
its test were approved. One worker committed just those paths with
`git commit --only -- bins.py test_app.py`. That commits the working
contents and replaces the staged entries for both files. Even if the files
on disk match the approval, a colleague's staged version can be lost.
Use this route only when both paths are yours to commit, including their
staged versions.

In a [second example](paper/research/rivets/README.md#what-if-the-draft-is-in-the-same-file)
a colleague had staged a draft of `bins.py` itself. The desk was on another
branch. The assigned release branch was available at the approved base.
The worker opened a linked checkout there, claimed the ticket, checked
the approved pair and committed only those files. It verified and sealed
that commit there. The original branch, staged draft and files stayed intact.

A linked worktree shares branch references. If the release branch is already
in use, coordinate with its owner. Forcing it into two folders lets a commit
in one move the other folder's branch.

**Fresh clone.** Inspect `sstack assignment` for shared briefs even before setup. Restore the matching
[host installation](../INSTALL.md) and missing runtime folders. Recheck the revision, jobs and permissions.
A brief carries no live claim, approval or verification result. If only a handoff arrived, confirm the
request and open a fresh local run with the same ID. See [resuming in a clone](../plugins/factory/references/assignment.md#resume-with-a-brief-only).
