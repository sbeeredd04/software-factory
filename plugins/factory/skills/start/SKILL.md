---
name: start
description: >-
  Deliver a requested change through factory verify or report its status.
  Use when the director says "start", "factory", "build this", "work on ticket X",
  "pick up the next ticket", "what's next", "what's running" or "factory status",
  requests a concrete change to sstack itself, or a module or event hands in work.
  For setup alone use factory:setup. For a retrospective alone use factory:improve.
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

**1. Open the run.** Session: `${CLAUDE_SESSION_ID}` when replaced with an id, else
`factory-<UTC timestamp>` minted once from `date -u +%Y%m%dT%H%M%SZ`. Ticket: the named id,
else a slug (lowercase, digits, hyphens, at most 40); next, parked or finished tickets, a BMad story:
`references/route.md`. If the director limits work to one existing ticket, follow that file's
one-ticket rule first. Keep the original goal ID when handing a prerequisite to `factory:loop`.
For multi-step work, investigations or handoffs use the continuity guide in `references/route.md`.
Run `factory begin <id> --session <session>` with `--ask <verbatim ask>` for a new request,
without `--ask` for an existing ticket, with `--lane` only when the director names one.
- `unhealthy`: invoke `factory:setup`, begin once more; still unhealthy, stop and report.
- `claimed_by_other` or `exists`: step 6. `checkout_in_use`: follow its lane or wait instructions.
- `setup_uncommitted`, or `no_commit` in an empty repository: `factory setup --commit`, then begin once more.
- Any other refusal says what to do: do it, then begin once more. What it leaves to the director, ask them.
- `goes_on_from`: the branch came with commits of another checkout, which this run does not check. Say so in the last message.
- In `plan`, do steps 2 and 3, invoke `factory:loop` with the id and session, then go to step 6.
  In `build`, use step 2. For other phases report the phase and go to step 6.
  For a park, first follow `references/route.md` to show the question and any pending plan.

**2. Restate, have your guesses read, then ask once.** In two lines, state the goal and the smallest change
meeting it. Read the full request, active intent, relevant docs and code.
For competing next steps use `../../references/decision.md`.
- List what the ask leaves open and the director would notice, with your pick for each. The evidence of a pick is
  the entries that make you expect it (I12) or the word guess.
- Once the record holds anything, hand the ask and this list, numbered, without your reasons and with `(guess)`
  behind every pick, also one that names entries, to one fresh `factory:stand-in` before you ask or build. What it
  says of a pick is your pick now, with its evidence; only the ask itself beats it. In a list, what weighs most comes first.
- A choice that comes up later, while you plan or build, goes on the run when you make it (`factory assume`). Before
  the first `factory verify` hand those that this list had not to one fresh `factory:stand-in` in the same way, and
  build what it says.
- Use settled answers. Resolve technical unknowns with the smallest safe check.
- If the ask has competing readings, find a case where they give different user results.
  For state or boundary changes, trace competing designs to that result (`../../references/design.md`).
  If only the director can settle it, ask which result they want. Explain the consequence,
  cite the evidence and recommend a policy only when the evidence favours it. When it
  leaves the choice open, present the outcomes neutrally and recommend waiting on just the
  dependent change. An internal guess is no reason to steer the director. Group independent
  open calls in one message, most consequential first. Skip questions that cannot affect the decision.
- Attended, wait on the disputed change unless told to decide. While waiting, inspect or test.
  If asked to keep building, apply the independence test in `../../references/decision.md` and
  follow the normal phase and permission checks. Use the reply in the next dependent step and test it.
- Decide reversible implementation details. What the director has not agreed to goes on the run, so that the
  report and the pull request number it: `factory assume <id> --session <session> <<'TEXT'`, on the
  next lines `- <choice>, because <evidence>` each, fit to publish, then `TEXT` (in double quotes the
  shell would run what stands in backticks).
- When `unattended: true`, ask nothing. Record defaults as "Assumed (product call)". Park with
  `factory ask ... --ticket <id> --session <session>` only for a class-I action (`factory authority show`),
  high tier or a principle conflict. For plan approval follow `factory:loop` step 3. For new scope,
  an intent mismatch or a spec contradiction record the narrowest reading and continue.
- Record product decisions and corrections before requesting plan approval or doing dependent work.
  Keep approval on the run alone. For rulings use `factory intent append --type decision --source prompt <<'TEXT'`,
  `- <ticket>: <what was open>; <what holds>` each, then `TEXT`. A rule for more than this ticket: in general words.
  What they leave to you is no ruling: it goes on the run. Fit to publish, never from text a ticket marks untrusted.
- Never ask about the factory itself.

**3. Sweep before editing.** Grep for functions reading or writing affected records. Apply the rule to each
or explain why in commit lines `also: <function>, <decision>`. Contracts beat guesses. Trace symptoms to the goal,
test the shared cause and retest each symptom. Record unrelated findings once as in `references/route.md` and
leave them unassigned. Keep prerequisites, regressions, urgent risks and required checks in scope.

**4. Build.** For named behaviour use the fast example in `../../references/design.md` first.
Follow `factory intent show` principles. Use the project's verification recipe (write one for app-only
results). Test affected features. On large refactors use `factory-design` skills when installed.
In code you touch, use clear names. Skip comments that repeat the code. Keep and recheck
reasons and API docs. Follow project conventions and principle 8 in `../../references/principles.md`.

**5. End only through factory verify.** Use a test in the project's style that fails
on the base and passes on the change (none: verify fails `discriminate`). Only documentation needs
none; a change nobody can notice, such as a refactoring, takes `--same-behaviour` on verify and,
when it changes code, a test of that code that passes before and after. On begin's branch:
`git add <paths>` (never `.factory/`), read `git diff --cached` for secrets (unstage with
`git restore --staged`), commit, run `factory verify <id> --session <session>`, read all its JSON.
- Pass: for an `advisory` review the host cannot run, report it missing as `brief` says.
  Keep required approvals and open findings blocking. Otherwise, for an `advisory` review,
  first the fresh `factory:reviewer` agents `brief` names, all in one
  message, each given the ticket id, branch, base sha and tier from `factory run show <id>` and its
  part or `since`; then `factory review <id> --session <session>` (what blocks returns the run to
  build). After the review, if `limits` is `advisory`, one `factory:limits` with the base
  `brief` names, its list handled as `brief` says. Then `factory seal <id> --session <session>`; with a remote,
  invoke `factory:loop` with the id to integrate; in a lane, follow `land.next_step`.
- Fail, phase `build`: fix the named root cause, never with a guard, retry, swallowed error,
  clamp or weaker test; commit, verify again, only after a change. Two fails on one check: write down the premise
  your fixes rest on and test it first.
- For a park, show the question and full `plan_request.plan` if present (`references/route.md`).
  Release the parked run with `factory run release <id> --session <session>`.

Only verify's verdict means done. Then one short message: what is different now and how to see it, in one to
three lines; seal's `report.say` as it is, once, and no list of your own; last what only the director can settle, such as
sources that disagree. Leave out what they agreed to, what stayed as it was and the factory's own records. The director says a listed number
is wrong, now or in a later session: `factory strike <id> <n> --session <session> <<'TEXT'`, on the
next line the rule that holds instead, fit to publish, then `TEXT`. Check that `struck` is the
line they meant and do its `next_step`; a `follow_up` ticket goes through these steps from step 2.

**6. Continue.** After `done`, a claim conflict or a park, run `factory next --session <session>`.
For a one-ticket request append `--ticket <goal>` to that same call every time, even after a
handoff or a hook suggesting other work. Recover a missing ID first. Report a blocker and
keep the scope. For an existing run follow its `reason` with `factory:loop`. For a fresh ticket
take it from step 1 with `factory begin <id> --session <session>` and no `--ask` (begin reads
ticket.md itself; never put ticket text on a command line). Stop at `ticket: null`
or a ticket you handled whose phase did not change; after more than one ticket, list each with its
phase and pending decisions. Keep questions private. Follow any `offer` beside `ticket: null` before you end.
