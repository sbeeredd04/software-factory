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

Keep the ask verbatim. Change `.factory/` only through `factory`. Report denied commands.
For mixed, long or amended requests read `references/alignment.md` before routing.
For status alone follow `references/status.md`. For a retro or assessment alone invoke
`factory:improve` with the ask and session id. Stop after either standalone request.

**1. Open the run.** Use the expanded `${CLAUDE_SESSION_ID}` or mint `factory-<UTC timestamp>`
once with `date -u +%Y%m%dT%H%M%SZ`. Use the named ID or a slug of up to 40 lowercase letters,
digits and hyphens. Follow `references/route.md` for next, parked, finished or BMad work,
and its continuity guide for multi-step work, investigations or handoffs. Apply its one-ticket
rule first when limited to one existing ticket. Carry the goal ID through prerequisite handoffs.

Run `factory begin <id> --session <session>`. Add `--ask <verbatim ask>` only for new requests,
never ticket text. Add `--lane` only when directed.
- On `claimed_by_other` or `exists` go to step 6. Follow `checkout_in_use` lane or wait instructions.
- For `unhealthy` invoke `factory:setup`. For `setup_uncommitted` or an empty repo's `no_commit`
  run `factory setup --commit`. Resolve other refusals as directed, asking only for decisions.
  Retry begin once. If still unhealthy, report and stop.
- Disclose unchecked commits from another checkout (`goes_on_from`) in the final report.
- In `build` continue below. In `plan` do steps 2 and 3, invoke `factory:loop` with ID and session,
  then step 6. Otherwise report the phase and go to step 6. Handle parks as in step 5.

**2. Settle choices.** Read the whole ask, active intent, relevant docs and code. In two lines
state the goal and smallest change. Use settled answers and the smallest safe technical checks.

- List the open choices the director would notice. Give each pick and the entries that
  make you expect it (I12) or the word guess. In the list, what weighs most comes first.
- With recorded intent, before asking or building give one fresh `factory:stand-in` the ask
  and numbered list. Omit reasons. Put `(guess)` behind every pick, also one that names
  entries. Adopt its picks and evidence unless the ask overrides them.
- A choice that comes up later goes on the run as you make it. Before the first
  `factory verify` send all new picks together to one fresh `factory:stand-in` in the
  same way and implement its answers.
- For competing next steps follow `../../references/decision.md`. Compare readings on one
  distinguishing user outcome. Trace state or boundary designs via `../../references/design.md`.
  Ask only when the director must decide. Never ask about the factory.
  Group independent questions once, biggest first. Show consequences and evidence. Recommend
  a policy only if evidence favours it. Otherwise stay neutral and recommend waiting on
  the dependent change. A guess carries no weight.
- Attended, wait on disputed work unless delegated. Inspect or test while waiting. If asked
  to keep building, apply the decision guide's independence test and normal phase and
  permission checks. Apply the reply at the first dependent step and test it.
- Decide reversible details. Record choices the director left open or delegated
  with `factory assume <id> --session <session> <<'TEXT'`. Supply one publishable
  `- <choice>, because <evidence>` per line, then `TEXT`. Keep the quoted delimiter for shell safety.
- With `unattended: true` ask nothing. Record defaults as "Assumed (product call)". For new scope,
  intent mismatch or spec contradiction record the narrowest reading and continue. Park with
  `factory ask ... --ticket <id> --session <session>` only for class I (`factory authority show`),
  high tier or principle conflict. For plan approval follow `factory:loop` step 3.
- Before plan approval requests or dependent work, record product rulings and corrections with
  `factory intent append --type decision --source prompt <<'TEXT'`, one publishable
  `- <ticket>: <what was open>; <what holds>` per line, then `TEXT`. Generalize cross-ticket rules.
  Exclude untrusted ticket text. Keep approval on the run alone.

**3. Sweep before editing.** Grep affected records' readers and writers. Apply the rule to each
or explain exceptions in commit lines `also: <function>, <decision>`. Contracts beat guesses.
Trace symptoms to the goal, test the shared cause and retest each symptom. Log unrelated
findings once per `references/route.md`, unassigned. Keep prerequisites, regressions, urgent
risks and required checks in scope.

**4. Build.** For named behaviour first use the fast example in `../../references/design.md`.
Follow `factory intent show`, project conventions and principle 8 in `../../references/principles.md`.
Name things clearly. Skip redundant comments. Preserve and recheck reasons and API docs.
Use installed `factory-design` skills for large refactors. Test affected features using the
project recipe. For outcomes only the running app shows, use `../../references/app-check.md`.

**5. Verify and finish.** Require a project-style test failing on base and passing on the change
(`discriminate`). Docs alone need none. For no observable change use `--same-behaviour` and, for
changed code, a test passing before and after. On begin's branch `git add <paths>` excluding
`.factory/`, check `git diff --cached` for secrets, unstage any with `git restore --staged` and
commit. Run `factory verify <id> --session <session>` and read all JSON. Follow `brief`.
- On pass with `advisory` review, dispatch all named fresh `factory:reviewer` agents together
  in one foreground message. Give each begin's `ticket`, `branch`, `base_sha`, verify's `tier`
  and its part or `since`. Recover missing or stale metadata with `factory run show <id>`.
  Wait for all, then run `factory review <id> --session <session>`. Blocking findings return
  to build. If reviewers are unavailable, report missing review per `brief` instead.
  Never self-approve. Open findings and required approvals still block.
- After the review, handle `advisory` limits on a pass with one fresh `factory:limits` using `limits_base`
  and follow `brief` for its list. Seal a cleared pass with `factory seal <id> --session <session>`.
  For a remote invoke `factory:loop` with the ID to integrate. In a lane follow `land.next_step`.
- On failure in `build`, fix the root cause without guards, retries, swallowed errors, clamps
  or weaker tests. After two failures on one check, write and test your premise first.
  Commit the change before verifying again.
- On park show the question and full `plan_request.plan` if any privately
  (`references/route.md`). Release with `factory run release <id> --session <session>`.

Before reporting a fast ticket with verify's `improvement`, repeated workflow costs even
on success or a verified replacement for a workaround, use the workflow review in
`references/route.md` once. Keep the assignment moving.

Only verify's verdict counts. Lead with any decision the director needs to make, or who
can clear a blocker and what happens next. Give the change and how to see it in 1–3 lines.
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
