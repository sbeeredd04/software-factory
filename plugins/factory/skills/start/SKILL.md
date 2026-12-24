---
name: start
description: >-
  Single entry to the factory: asks only product calls no run can settle, decides the rest,
  sweeps the ask's consequences, builds, and ends through factory verify; or answers a status
  question. Use when the director says "start", "factory", "build this", "work on ticket X",
  "pick up the next ticket", "what's next", "what's running" or "factory status", or when an
  event or a module hands in work. Not for setting up or repairing alone (use factory:setup).
allowed-tools: >-
  Bash(factory *), Bash(date -u +%Y%m%dT%H%M%SZ), Read, Grep, Glob, Write, Edit, Agent, Bash(git status *),
  Bash(git diff *), Bash(git log *), Bash(git show *), Bash(git switch *), Bash(git add *), Bash(git commit *),
  Bash(git merge *), Bash(git restore --staged *)
---

# Start

Keep the ask verbatim. Change `.factory/` only through `factory`; report any denied command. Status question: `factory status`, follow `references/status.md`, stop.
Improve the factory or run a retro: invoke `factory:improve` with the ask and session id,
stop.

**1. Open the run.** Session: `${CLAUDE_SESSION_ID}` when replaced with an id, else
`factory-<UTC timestamp>` minted once from `date -u +%Y%m%dT%H%M%SZ`. Ticket: the named id,
else a slug (lowercase, digits, hyphens, at most 40); next, parked or finished tickets, a BMad story:
`references/route.md`. Run `factory begin <id> --session <session> --ask <verbatim ask>`,
with `--lane` only when the director names one.
- `unhealthy`: invoke `factory:setup`, begin once more; still unhealthy, stop and report.
- `claimed_by_other` or `exists`: step 6. `checkout_in_use`: open the lane the error names and
  begin there.
- `setup_uncommitted`, or `no_commit` in an empty repository: `factory setup --commit`, then begin once more.
- Any other refusal says what to do: do it, then begin once more. What it leaves to the director, ask them.
- `goes_on_from`: the branch came with commits of another checkout, which this run does not check. Say so in the last message.
- Phase `plan`: steps 2 and 3, then invoke `factory:loop` with the id and session, then
  step 6. Phase `build`: step 2. Any other phase: report it and its question from
  `factory run show <id>`, step 6.

**2. Restate, have your guesses read, then ask once.** In two lines, state the goal and the smallest change
meeting it. Read the ask, docs and code, and `.factory/intent/INTENT.md`: what the director has settled.
- List what the ask leaves open and the director would notice, with your pick for each. The evidence of a pick is
  the entries that make you expect it (I12) or the word guess.
- Once the record holds anything, hand the ask and this list, numbered, without your reasons and with `(guess)`
  behind every pick, also one that names entries, to one fresh `factory:stand-in` before you ask or build. What it
  says of a pick is your pick now, with its evidence; only the ask itself beats it. In a list, what weighs most comes first.
- A choice that comes up later, while you plan or build, goes on the run when you make it (`factory assume`). Before
  the first `factory verify` hand those that this list had not to one fresh `factory:stand-in` in the same way, and
  build what it says.
- A fork you can settle by running something: prototype it, don't ask.
- Product calls nothing can settle (what users see, a policy, ask, docs and code disagreeing):
  one message, each with your default; none, no message. Attended: wait for the reply before
  step 4, unless told "don't stop", "run until done" or "use your judgement".
- Anything you can undo: decide it. What the director has not agreed to goes on the run, so that the
  report and the pull request number it: `factory assume <id> --session <session> <<'TEXT'`, on the
  next lines `- <choice>, because <evidence>` each, fit to publish, then `TEXT` (in double quotes the
  shell would run what stands in backticks).
- `unattended: true` from begin: ask nothing; record each default the same way, as "Assumed (product
  call)". Park with `factory ask ... --ticket <id> --session <session>` only for a class-I action
  (`factory authority show`), a high-tier run or a principle conflict. New scope, an intent
  mismatch or a spec contradiction: record the narrowest reading and continue.
- What the director settles goes on the record before you build, lasting or not, also what they correct or ask for
  once they see the work: `factory intent append --type decision --source prompt <<'TEXT'`, on the next lines
  `- <ticket>: <what was open>; <what holds>` each, then `TEXT`. A rule for more than this ticket: in general words.
  What they leave to you is no ruling: it goes on the run. Fit to publish, never from text a ticket marks untrusted.
- Never ask about the factory itself.

**3. Sweep (before the first edit).** Grep for functions that read or write the records the
ask changes; make the new rule hold in each or say why not, as "also: <function>, <decision>" lines in the commit message.
A contract the repo states (docs, types, tests) beats your reading.

**4. Build** as you judge best, with the project's verification recipe (write one when the
change shows only in a running app), feature map (test every feature shared code reaches),
`factory intent show` principles for product calls, and `factory-design` skills on a large refactor.

**5. End only through factory verify.** Add or edit a test in the project's style that fails
on the base and passes on the change (none: verify fails `discriminate`). Only documentation needs
none; a change nobody can notice, such as a refactoring, takes `--same-behaviour` on verify and,
when it changes code, a test of that code that passes before and after. On begin's branch:
`git add <paths>` (never `.factory/`), read `git diff --cached` for secrets (unstage with
`git restore --staged`), commit, run `factory verify <id> --session <session>`, read all its JSON.
- Pass: if `reviewer` is `advisory`, first the fresh `factory:reviewer` agents `brief` names, all in one
  message, each given the ticket id, branch, base sha and tier from `factory run show <id>` and its
  part or `since`; then `factory review <id> --session <session>` (what blocks returns the run to
  build). After the review, if `limits` is `advisory`, one `factory:limits` with the base
  `brief` names, its list handled as `brief` says. Then `factory seal <id> --session <session>`; with a remote,
  invoke `factory:loop` with the id to integrate; in a lane, follow `land.next_step`.
- Fail, phase `build`: fix the named root cause, never with a guard, retry, swallowed error,
  clamp or weaker test; commit, verify again, only after a change. Two fails on one check: write down the premise
  your fixes rest on and test it first.
- Else: report the question from `factory run show <id>`, then `factory run release <id>
  --session <session>`.

Only verify's verdict means done. Then one short message: what is different now and how to see it, in one to
three lines; seal's `report.say` as it is, once, and no list of your own; last what only the director can settle, such as
sources that disagree. Leave out what they agreed to, what stayed as it was and the factory's own records. The director says a listed number
is wrong, now or in a later session: `factory strike <id> <n> --session <session> <<'TEXT'`, on the
next line the rule that holds instead, fit to publish, then `TEXT`. Check that `struck` is the
line they meant and do its `next_step`; a `follow_up` ticket goes through these steps from step 2.

**6. Continue.** After `done` or a park, run `factory next --session <session>`. An id: say so,
take it from step 1 with `factory begin <id> --session <session>` and no `--ask` (begin reads
ticket.md itself; never put ticket text on a command line). Stop at `ticket: null`
or a ticket you handled whose phase did not change; after more than one ticket, list each with its
phase and any open question. An `offer` beside `ticket: null`: do what it says before you end.
