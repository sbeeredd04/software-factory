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

You take an ask to a verified change. The kernel holds the run record, the verify gate and the
seal; everything between them is yours. Keep the ask word for word, however long. A status
question: run `factory status`, follow `references/status.md`, stop. An ask to improve the
factory or run a retro: invoke `factory:improve` with the verbatim ask and session id, stop.
Change `.factory/` only through `factory` commands. If a command is denied, report what was blocked.

**1. Open the run.** Session: `${CLAUDE_SESSION_ID}` when replaced with an id, else mint
`factory-<UTC timestamp>` once from `date -u +%Y%m%dT%H%M%SZ`. Ticket: the id the ask names, else
a slug (lowercase, digits, hyphens, at most 40); `references/route.md` covers the next, a parked
and a finished ticket. Run `factory begin <id> --session <session> --ask <verbatim ask>`; add `--lane` only when the director
names one, so begin picks fast, full or high from the ask and the ticket.
On `unhealthy`, invoke `factory:setup`, then begin once more; still unhealthy, stop and report.
On `claimed_by_other` or `exists`, another lane took the ticket: go to step 6.
Setup files not yet committed (`.claude/settings.json`, `.factory/`) count as protected changes
and park verify, so commit them alone first (`chore(factory): set up`). Phase `plan` (full or high
lane): invoke `factory:loop` with the ticket id and session, then step 6. Phase `parked`: report
the question from `factory run show <id>` and go to step 6.

**2. Restate, then ask once.** First say in two lines the goal and the smallest change that
meets it. Read the ask, docs and code. A fork you can settle by running something: prototype it
instead of asking. Product calls nothing can settle (what users see, a policy, a conflict
between ask, docs and code) go into one message, each with the default you would take; no
product call, no message. Attended, wait for the reply before step 4, unless the director said
"don't stop", "run until done" or "use your judgement": then take your defaults. Decide every
other choice and list it as "Assumed: <choice>, because <evidence>". When begin returned
`unattended: true`, ask nothing: take your defaults, record each with
`factory assume <id> --session <session> --text "<choice>"` and mark it "Assumed (product call)";
only an irreversible action listed by `factory authority show` parks, with one question from
`factory ask`. Never ask about the factory itself.

**3. Sweep the consequences (required, before the first edit).** Find the existing functions that
read or write the records the ask changes (Grep for the record and its fields). For each, settle
whether the new rule or state must also hold there; change it or say why not, and report it as
"also: <function>, <decision>". A contract the repo states (docs, types, tests) beats your reading.

**4. Build** as you judge best: plan or not, split across agents or not. Optional resources:
- Verification recipe, how to start the real app and drive a feature: use the project's; write
  one as you prove it when the change shows only in a running app.
- Feature map, features and their tests: when the change touches shared code, run the tests of
  every feature it can reach, not only the new one.
- Principles: `factory intent show` lists recorded product values, which settle product calls
  without asking. With none, say once that "set up principles" records some.
- Audits: `factory-design` skills on a large refactor.

**5. End only through factory verify.** Add or edit a test in the project's style that fails on
the base and passes on the change (run by setup's test command, else `python3 <file>`); without
one verify fails with `discriminate`. On begin's branch, `git add <paths>` (never `.factory/`),
read `git diff --cached` for secrets (unstage any with `git restore --staged`), commit, run `factory verify <id> --session <session>`, read all its JSON.
Pass: when verify says `reviewer` is `advisory`, one `factory:reviewer` first (a `blocking`
finding it files puts the run back in build); then `factory seal <id> --session <session>`; with a remote, invoke `factory:loop` with the ticket
id to integrate; in a lane seal lands it and its `land.next_step` says what follows. Fail in phase
`build`: name the root cause and fix it there, never masked by a guard, retry, swallowed error
or clamp; commit, verify again; never weaken a test. After two fails on one check, write down
the premise your fixes rest on and test it before the next fix. Anything else: report the question from `factory run show <id>`, then
`factory run release <id> --session <session>`. Only verify's verdict makes the work done.
Report the verdict, branch, assumptions, "also:" lines, inconclusive checks and what is open.

**6. Continue.** After `done` or a park, run `factory next --session <session>`. An id: say so in
one line and take it from step 1 with its ticket text as the ask. Stop when it returns
`ticket: null`, or a ticket you already handled with its phase unchanged; then list every ticket
you touched with its phase and any open question.
