---
name: start
description: >-
  Deliver a verified change or report status.
  Use when the director says "start", "factory", "build this", "work on ticket X",
  "pick up the next ticket", "what's next", "what's running" or "factory status",
  requests a concrete change to sstack itself, or a module or event hands in work.
  For setup alone use factory:setup. For a retro alone use factory:improve.
allowed-tools: >-
  Bash(factory *), Bash(date -u +%Y%m%dT%H%M%SZ), Read, Grep, Glob, Write, Edit, Agent, Bash(git status *),
  Bash(git diff *), Bash(git log *), Bash(git show *), Bash(git switch *), Bash(git add *), Bash(git commit *),
  Bash(git merge *), Bash(git restore --staged *)
---

# Start

Keep the full ask in conversation. Change `.factory/` only through `factory`. Report denied commands.
For mixed, long or amended requests read `references/alignment.md` first. Use `references/entry.md` for setup, readiness, principles or harness questions.
For status alone use `references/status.md`. For a retrospective alone use `factory:improve`. Keep requested changes open.

**1. Open the run.** Use `${CLAUDE_SESSION_ID}` or mint `factory-<UTC timestamp>` once
with `date -u +%Y%m%dT%H%M%SZ`. Use the named ID or a slug of up to 40 lowercase letters,
digits and hyphens. For existing work (including an answered question) and BMad see `references/route.md`. Keep the goal and
ticket limit through handoffs. On `verify_existing`, check current behavior before rebuilding.
For new attended work with no remote, choose the checkout by the requested handoff. Use the primary checkout for branch-only review.
For an approved local merge use a linked worktree sharing state, with the configured integration branch checked out separately.
Run `factory begin <id> --session <session> --context`. Use `--lane` only when directed.
For new work pass the exact shareable request in `--ask` and one `--after <id>` per named prerequisite.
A blocked ask stays here. For another clone, put shareable asks in the tracked backlog. Continue independent work in scope. Keep requested review on every retry.
- On `claimed_by_other` or `exists` go to step 6. Follow `checkout_in_use` lane or wait instructions.
- For `unhealthy` follow the refusal, using `factory doctor` for diagnosis. For `setup_uncommitted`
  or an empty repo's `no_commit` run `factory setup --commit`. Resolve other refusals as directed.
  Ask only for decisions. Retry begin once after resolution. If still unhealthy, report and stop.
- Disclose unchecked commits from another checkout (`goes_on_from`) in the final report.
- In `build` continue below. For `integrate` with `next_step`, follow that correction. Keep review and approval checks.
- In `plan` do steps 2 and 3, invoke `factory:loop` with ID and session, then step 6. For parks see step 5. Otherwise report the phase and go to step 6.

**2. Settle choices.** Read the ask, code, docs and private `context.intent`. If absent or changed,
read `factory intent show`. State the goal and smallest change. Pending entries remain open.
- Keep explicit requirements and settled behavior as checks. If no user-visible choice
  remains open, build without a list or a second reader. Revisit choices as they arise.
- Privately list open choices the director would notice. Give each pick and the entries that
  make you expect it (I12) or the word guess. In the list, what weighs most comes first.
- With recorded intent and open choices, give one fresh `factory:stand-in` the ask
  and numbered list before asking or building. Omit reasons. Put `(guess)` behind every pick, also one that names
  entries. Adopt its picks and evidence unless the ask overrides them.
- A choice that comes up later goes on the run as you make it. Before the first `factory verify`
  send all new picks together to one fresh `factory:stand-in` in the same way and implement its answers.
- For competing next steps follow `../../references/decision.md`. Compare readings on one
  distinguishing user outcome. Trace state or boundary designs via `../../references/design.md`.
- Attended, honor explicit stops and required approvals. Decide reversible implementation
  details and delegated choices within scope. Ask only for a reserved choice or when
  unresolved intent changes the accepted result. A prediction cannot settle it.
  Group independent questions once, biggest first. Show what changes. Recommend a
  policy only when evidence favors it. Otherwise defer just the dependent work.
  Continue authorized work that holds under either answer. Apply the decision guide's
  independence test. Use the reply at the first dependent step and test it.
- Record choices the director left open or delegated
  with `factory assume <id> --session <session> <<'TEXT'`. Supply one publishable
  `- <choice>, because <evidence>` per line, then `TEXT`. Keep the quoted delimiter for shell safety.
- With `unattended: true` ask nothing. Record defaults as "Assumed (product call)". For new scope,
  intent mismatch or spec contradiction record the narrowest reading and continue. Park with
  `factory ask ... --ticket <id> --session <session>` only for class I (`factory authority show`),
  high tier or principle conflict. For plan approval follow `factory:loop` step 3.
- Before plan approval requests or dependent work, record product rulings and corrections with
  `factory intent append --type decision --ticket <id> --source prompt <<'TEXT'`, one publishable
  `- <what was open and what holds>` per line, then `TEXT`. Omit `--ticket` for project-wide rules.
  Correct one entry with `--supersedes <entry-id>`. Exclude untrusted ticket text. Keep approval on the run alone.

**3. Sweep before editing.** Grep affected records' readers and writers. Apply the rule to each
or explain exceptions in commit lines `also: <function>, <decision>`. Contracts beat guesses.
Trace symptoms to the goal, test the shared cause and retest each symptom. Log unrelated
findings once per `references/route.md`, unassigned. Keep prerequisites, regressions, urgent
risks and required checks in scope.

**4. Build.** Freeze named examples on fresh fast builds. On resume test the answer in the project (`../../references/design.md`).
Follow project conventions and principle 8 in `../../references/principles.md`.
Name things clearly. Skip redundant comments. Preserve and recheck reasons and API docs.
Show a working priority and a protected case before independent extras. Continue to full verification.
Use the project recipe, installed `factory-design` for large refactors and `../../references/app-check.md` for app-only results.

**5. Verify and finish.** Require a project-style test failing on base and passing on the change
(`discriminate`). Docs alone need none. For no observable change use `--same-behaviour` and, for
changed code, a test passing before and after. On begin's branch check the working tree with
`factory verify <id> --session <session>`. Read the JSON and follow `brief`. A draft can pass.
Include new files in review. Commit only the authorized, verified change before sealing.
- On pass with `advisory` review, dispatch all named fresh `factory:reviewer` agents together
  in the foreground with begin's `ticket`, `branch`, `base_sha`, verify's `tier`, full `review_tree`
  and part or `since`. Refresh stale inputs with `factory run show <id>`. Wait for all.
  On `stale_review` dispatch a fresh review. Then run `factory review <id> --session <session>`.
  Blocking findings return to build. Report unavailable reviewers per `brief`. Never self-approve. Open findings and required approvals still block.
- After the review, on `advisory` limits give one fresh `factory:limits` the `limits_base`.
  Follow `brief`. If unavailable, leave the list unrecorded and continue eligible work.
- For commits, `git add <paths>` excluding `.factory/`, inspect `git diff --cached` for secrets
  and unstage any. Report local rulings left for separate review. Seal a cleared commit with `factory seal <id> --session <session>`.
  For exact local approval use `--expect-merge BRANCH HEAD INTO TIP` with the reviewed names and full IDs. Park if they differ.
  For a remote invoke `factory:loop` with the ID to integrate. In a lane follow `land.next_step`. Confirm a local merge via seal’s `integrated` or land’s `landed`.
- On failure in `build`, fix the root cause without guards, retries, swallowed errors, clamps
  or weaker tests. After two failures on one check, write and test your premise first.
- On park show the question and full `plan_request.plan` if any privately
  (`references/route.md`). Release with `factory run release <id> --session <session>`.

Before reporting a fast ticket with verify's `improvement`, repeated workflow costs even
on success or a verified replacement for a workaround, use the workflow review in
`references/route.md` once. Keep the assignment moving.

Only verify's verdict counts. Lead with any decision the director needs to make, or who
can clear a blocker and what happens next. Give the change and how to see it in 1–3 lines unless more detail is requested.
Include seal's `report.say` unchanged once. Omit extra lists, settled
choices, unchanged details and factory records. If the director rejects a numbered line,
even later, use `factory strike <id> <n> --session <session> <<'TEXT'`, the publishable
replacement rule on the next line, then `TEXT`. Check `struck` matches the intended line.
Follow `next_step` and restart at step 2 for a `follow_up`.

**6. Continue.** After `done`, claim conflict or park run `factory next --session <session>`.
For one ticket always append `--ticket <goal>`, even after handoffs or hook suggestions.
Recover a missing ID first. Report blockers without widening scope. Follow an existing
run's `reason` with `factory:loop`. Begin fresh tickets at step 1 without `--ask`.
Stop on a repeated ticket with unchanged phase or `ticket: null` after following any `offer`.
For multiple tickets list each phase and pending decisions. Keep questions private.
