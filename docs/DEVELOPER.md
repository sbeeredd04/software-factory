# Make one change with sstack

Use sstack when you want to check a change against the original request, correct a decision later
or resume work in another session. A direct edit with the project's usual tests can be enough for a typo.

[Install for your host](../INSTALL.md) · [Explore the sstack feature map](../FEATURES.md) · [Choose a skill](hosts/README.md) · [Find a file](#what-goes-into-git)

## Start in chat

Use `$sstack` in Codex, `/sstack` in Cursor or `/factory:start` in Claude Code. After setup, try a read first.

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
the reference goes stale. Use `--remove` in place of `--test ...` to withdraw it.
The inventory distinguishes **assigned** from **unassigned**. Inspect `verify` for
actual failures and skips. `feature evidence` rechecks the latest kernel pass
against this checkout without rerunning commands. A stale pass needs fresh verification.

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

A repeat across tickets can return one `improvement` suggestion with two failures
and a comparable success. Follow [the lesson review](../plugins/factory/skills/improve/references/promote.md#project-lessons).
A preview is read-only. Consent can save a project lesson to the existing intent log.
Workflow lessons appear on later starts. Investigation lessons can break ranking
ties in `improve --brief`. Use the returned rollback command to withdraw it after approval. The digest stays with the lesson across branch switches. It cannot install a plugin,
authorize a command or override the current request. Saving or withdrawing one
changes the active intent used by high-risk plan approvals. If a plan is already
under review, consider recording the lesson after that work finishes.

## When the check you expected is missing

Run `sstack feature affected --file src/rates.py`. Follow `reasons` from the
changed file to the feature that writes the value and then to its reader.
Seeing the file under a different task can hide a missing link. Check the
contract and run the reader's command directly if that link is uncertain.

If pricing owns the file, use `sstack feature update pricing --file src/rates.py`
with the intended file list. Preview again and compare `sstack feature parallel`.
Hold competing edits to that file. A separate label change can still proceed.
A read without a writer may come from an external supplier.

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

## What can I work on now?

> $sstack Show me which ticket is active, who holds it and what needs checking next. Inspect only.

Run `sstack status --work` to find open runs. It keeps the original request and review text out of
the summary. The output still includes local IDs, session labels and checkout locations. Review it
before sharing. An empty handoff list can coexist with active work.

When a pull request is waiting, read **wait** on its run. It names the pull request,
the last observed cause, who can act and what to check next. Status reads local records.
Use `sstack pr sync` to refresh the evidence before resuming work.

For example, a running verification job needs time on GitHub. A required review needs
a reviewer. If the expected `factory/verify` job is missing, the agent should check
workflow registration. A different passing job cannot satisfy that requirement.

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

Follow the active decision where it changes the old request. A stale brief
can still describe work that was withdrawn. Check who holds the ticket before
editing. The commands above do not claim it. If the result has arrived, compare
its contents against the requested outcome. The provider can exit successfully
with the wrong car number.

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
content. The inventory cannot tell you whether an indexed file changed or was ever committed.
Check `healthy` and `faults` in doctor. The assignment shows the
available brief and local work. A missing local run is expected in a new clone. For frozen examples,
`sstack verify-lock preview-order` checks file hashes. Inspect `ok` and `mismatches`. It does not run the tests.

## Git shows my merge, but the worker stopped

Check the run phase and claim before acting. If the run is still in
`integrate`, retry `sstack land ID --session S` with the valid claim.
When the integration branch already contains the verified head, sstack
can finish without a second merge. A receipt written later can name
a newer tip. Your branch still checks changes it inherited.
If the run is already in `report`, finish the report, advance to
`done` and release the claim.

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
