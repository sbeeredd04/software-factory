# sstack

**Release candidate 1.1.0-rc.7** · [Product requirements](docs/PRD.md) · [Hand off an assignment](plugins/factory/references/assignment.md) · [Research paper](docs/paper/README.md)

sstack helps you direct coding agents through a backlog while protecting the features people
already use. You decide how the product should work. The agent records those decisions,
checks which features share files or data, builds on a branch and replays examples from
earlier work. You can correct a decision by its number.

The `sstack` and `factory` executables share a kernel and project state. Existing installations
keep the `software-factory` marketplace and `factory` plugin identifiers.

[Make your first change](docs/DEVELOPER.md) · [Find affected features](FEATURES.md) · [Choose a host](docs/hosts/README.md) · [Install locally](INSTALL.md) · [Compare all 16 skills](docs/hosts/README.md#all-16-skills)

[Install one personal entry](INSTALL.md#one-personal-entry-for-local-projects) for local
repositories. In Claude Code or Cursor try `/sstack Build the invoice preview and preserve CSV order`.
In Codex start with `$sstack`. Existing plugin and project skill names still work.

To inspect first, ask for **readiness**. The [personal install guide](INSTALL.md#one-personal-entry-for-local-projects)
shows the full terminal command. Short commands such as `sstack readiness` assume the trusted release is on your PATH.
A healthy installation can still lack project principles or verified regression checks.
Review the [onboarding requirements](docs/hosts/onboarding.md) and [remaining work](docs/hosts/tasks.md).
Live editor discovery and enforcement remain unverified.

The [first review edition](docs/paper/README.md) asks when a developer's decision prevents rework and how to keep it effective in later releases. A [small experiment](docs/paper/research/composition.py) shows how two
changes can pass their own checks and together cancel a confirmed booking.

## What can I work on now?

Run `sstack status --work` for open runs or `sstack status --work --ticket preview-order --session my-session`
for one goal. Supply the session you are using. Compare the owner, branch, last recorded result and what
can proceed. [Read a worked example](docs/DEVELOPER.md#what-can-i-work-on-now) before taking over a ticket.

For a shorter update, try `sstack status --work --handoff`. [Choose the detail for
one reply](docs/DEVELOPER.md#choose-how-much-to-see) without editing shared settings.

## What will change in my repository?

Ask “Show me where this project's decisions, tests and open work live. Leave everything alone.”
Or run `sstack status --files`. It groups project files by Git visibility and locates live records
even if you're working in a linked checkout. A clean branch can have a ticket containing your
original request in another checkout. Review that ticket before sharing.
[See the project file guide](docs/DEVELOPER.md#what-goes-into-git).

## What comes with setup

The [nine working principles](docs/PRINCIPLES.md) are built in. Your project's
intent record starts empty. When an agent edits a function, it should skip
obvious narration and keep the constraints behind the code. A comment saying
that a kiosk accepts only whole nickels can prevent a future pricing mistake.

The [assignment check](plugins/factory/references/assignment.md) flags a task,
decision, constraint or job that would disappear in a rewrite. Move the same
task between open and completed as its status changes. A [progress warning](plugins/factory/references/progress.md)
suggests when to recheck a line of inquiry. It cannot grant permission or
mark the work done.

## What it looks like

You type one line:

> After the last ferry of the night, the app says there are no more sailings. It should show the next one.

The agent answers before it changes a file (a reply from our tests, shortened):

> I reproduced it: `python3 -m ferryfare next HAV --at 2027-03-01T23:00` prints "No more sailings from HAV today." I haven't
> edited anything yet, because the fix leaves some choices you'd notice:
>
> 1. **Later-day sailing:** show its day and date, as in `HAV Tue 2 Mar 06:40 -> TAR 07:25`.
> 2. **Days with no service:** skip ahead to the next sailing, however many days away.
> 3. **Ports with no departures at all:** say "No sailings from OSP."
>
> Strike or change any of these, or say "go" and I'll build it as listed.

After the build it reports in the same way: which branch holds the work, what it assumed, the limits it added, the
older tests that no longer hold, each with a number. "Number 2 is wrong, a lost DVD costs 10 euros" is enough to have it
changed.

## What it does

- **It asks about consequential choices.** The agent reviews open choices against earlier
  decisions. It can settle reversible details within scope. When an answer matters, it
  pauses the dependent change and continues work the answer cannot affect.
- **It tries to decide as you would.** Before choosing, it reads the project record. Once
  that is anything at all, a second agent, which has made none of the picks, writes the other way beside each one and decides
  it again from your record. It runs on Claude Opus, whatever your session runs on, and took 41 seconds in the median of 82
  looks, 83 for the longer lists of larger requests. With `/factory:start` each line also says what it rests on, entries of your
  record or a guess, and what comes up while it builds goes to a fresh second agent as well, before the first check.
- **It lists what it decided, by number.** Assumptions, limits nobody asked for, earlier tests the change overturns, and a
  claim that nothing changed for the user. You take a line back by its number, now or next week. Read the list to its end: on
  requests for a day's work it had 14 to 32 lines, a model in the person's place still struck one in five, and those stood all
  over the list.
- **It keeps what you settle.** "From now on, infants never count as passengers", said in passing, goes into the project's
  intent record, and so does every answer and correction, each with the case it came from. A pick of the agent that you only
  let stand does not: it is no ruling of yours. Later sessions read the record before they change behaviour.
- **Done means checked.** A change ends only through `factory verify`: its test must fail on the code as it was and pass
  on the change, and the examples of every finished ticket are run again. The agent that builds cannot edit the examples it
  builds against. A change with no test to write (only documentation, or a refactoring) passes with that said in the report.
- **It keeps going.** After one ticket it takes the next workable one, until the backlog is empty or everything left waits
  for you.
- **It looks ahead.** When nothing is left to do, the report ends with three pieces of work that you will likely want next, A to
  C, each with what in your record speaks for it or the word that it is a guess. It begins none of them. One letter is enough to
  have one done, and that starts like any request, with the choices it leaves open.
- **It asks little.** Product calls that nothing in the project settles, and risky or irreversible steps. It decides the
  rest and lists it.

"Verified" means the checks ran and hold. It does not mean that the agent understood you: that is what the two lists are for.

## Keep a release on course

In a configured checkout, a session limited to an existing ticket can use the following
commands. The equivalent `factory` commands use the same records.

```sh
sstack focus --ticket release-report --session release
sstack next --session release
sstack feature affected --file src/fees.py
```

The first command remembers the original goal. The next may name a prerequisite.
A completed or blocked goal cannot redirect this session to the rest of the backlog.
Use `sstack focus --clear --session release` to reopen that queue once the assignment
changes. A host session ID takes precedence over a worker label. Carry the goal explicitly
into a new manual session.

The preview explains how changes can reach downstream readers. Check unmatched paths,
untested features and the behaviour the user sees. The actual verification and landing
checks use their own Git bases.

For a long external job, [record the start and exit](plugins/factory/skills/loop/references/continuity.md).
A clean Git diff can hide work in ignored files. A start without an exit tells the next
agent to check the original job before repeating it.

## Decide what to ask

A long brief can leave one important choice open. Suppose a boat leaves on Monday and
arrives on Tuesday. The product groups crossings by service date. If an approved rule
settles the date, use it. Otherwise ask which day the crossing should appear under.
Give the consequences in terms of the result the developer will see. A retired
spreadsheet alone cannot justify recommending a policy.

The [decision guide](plugins/factory/references/decision.md) follows a request back
to the prerequisites that make it possible. Use local evidence first, continue safe
independent work and apply an answer to the next dependent decision. A product
answer does not grant permission to publish.

## Find the design mistake before building

What would happen if a customer cancelled the same order twice? Two designs can
both say “cancelled” twice. Only one puts the stock back once. The [design
guide](plugins/factory/references/design.md) starts with existing behaviour,
compares plausible changes and follows the result to its next reader. Ask the
owner only when the evidence leaves a consequential product choice open.

For small finite models, [sstack distinguish](plugins/factory/references/distinguish.md)
finds a shortest sequence on which two designs disagree. Try the
[stock example](plugins/factory/references/distinguish.json) from this checkout.

```sh
plugins/factory/bin/sstack distinguish < plugins/factory/references/distinguish.json
```

For a fresh ticket on a clean checkout, `sstack freeze <id> --before-build`
records the base commit and example lock together. Check the failure before
editing the product. Ordinary freeze still works for changes already underway.

The [model check](docs/paper/research/design_flow/grid.md) tests the search.
The [verification replay](docs/paper/research/design_flow/verification.md) shows
which patch the retry catches. The [agent pilot](docs/paper/research/design_flow/workers/README.md)
asks whether agents supply a useful example before editing.

## Learn from recurring failures

Suppose inventory went stale on two pages. The next change adds a third page.
A rule that names the first two pages misses it. The more useful question is
which views read the stock ledger and when those views are refreshed.

After a difficult ticket, the loop can point out a repeated check and a
successful comparison. It keeps working on the assigned outcome. To investigate
in a configured project, ask for `sstack improve` or inspect the records directly.

```sh
sstack improve --brief
sstack improve --brief --ticket inventory-search
```

Use your own ticket ID on the second line. The brief cites examples. Inspect those
records before attributing a common cause. A later pass on a different command
leaves the original failure unresolved. If two bugs merely share a test suite,
keep the incidents separate.

A change to the workflow earns a [paired trial](plugins/factory/skills/improve/references/trial.md)
on fresh work, a handoff and an unaffected case. With measurements in hand, run
`sstack improve --trial < comparison.json`. Use [named outcomes](plugins/factory/skills/improve/references/named.json)
to reject a proposal that trades a working capability for another. Historical counts
alone cannot expose that substitution. Even a successful trial leaves adoption to the developer.

After review, [save a project lesson](plugins/factory/skills/improve/references/promote.md#project-lessons)
for later starts or for the next investigation of that check. To see which behavior a change
could break, [trace a line through the feature map](docs/DEVELOPER.md#trace-a-change-to-a-behavior).

## What we measured

| Question | Result |
| --- | --- |
| Did the agent use the owner's reply? | In [40 new sessions](docs/paper/research/questions/README.md) all four entries asked and applied 4/4 available decisions, waited on one unavailable decision and completed all five settled tasks directly. [16 further sessions](docs/paper/research/questions/shadow/README.md) tested recommendations. |
| Can we improve the investigator itself? | In [nine Claude Code sessions](docs/paper/research/investigator/README.md), the new report took 9 file reads against 33 for the old one. Both found all three diagnoses on synthetic histories. Human time was unmeasured. |
| What helped with underspecified requests? | In [24 matched tasks](docs/paper/research/intake.md), sstack passed 19 on the first delivery, plain Claude Code 7, pstack 3 and a three-line reminder 18. The owner was simulated. |
| What if a developer changes a rule? | [All four conditions](docs/paper/research/desk/README.md) implemented an explicit correction. A [separate verifier study](docs/paper/research/correction.md) shows why a test must also be updated. |
| How many features passed by a shared deadline? | In a [four-minute trial](docs/paper/supplement.md#how-much-could-each-workflow-deliver-in-four-minutes), pstack had 14 and sstack seven at two minutes. Both had 26 by three minutes. One worker per workflow on reused tasks, with no deployment. |
| Does saying the request back help? | 24 one-line requests, one session each: 20 came out right with it, 7 without |
| Does the list at the end help? | 72 runs that nobody could answer: 23 right. After the person read the list once and struck what was wrong: 58 |
| Is a recorded rule followed later? | in 92 of 92 later runs. In 36 sessions without a command 71 of the 72 things that the person settled got on the record, a rule said in passing in 35 of 36 (8 of 12 in an earlier test) |
| Does the agent write its own guesses down as your rules? | It did: 57 of the 91 entries that 24 sessions wrote were picks that the person had only let stand. With one sentence more 0 of 31 |
| Do everyday changes pass the gate? | 28 of 28, after we found that a corrected README, a refactoring and a struck line could not |
| How do other stacks do on the same 24 requests? | Right when first delivered: sstack 19, BMAD 15, plain Claude Code 7, pstack 3. In an earlier run, which began at 19, 13, 3 and 3, the person then read the result once and had it corrected: 21, 18, 18, 20. On small changes one careful read of the result does as well |
| Do you need a stack for that? | No. Three lines in `CLAUDE.md` got 18 of 24, and kept a rule given once in 12 of 12 cases, as sstack did |
| Can an agent foresee what nobody said? | In part, once you have settled things before. Of the wishes that 31 one-line requests left out, finished code met 26% without a past, 53% with your earlier rulings on record, 65% when the choices were listed in a step of their own, and 74% when a second agent then decided the guesses again (nine points, where we had asked for ten). There that agent ran on Claude Sonnet. On new requests, where we only read the lists, the same look by Claude Opus raised the share from 34 to 49%, from 59 to 67% and from 63 to 71% |
| Does that hold for a real person? | In part. On 138 decisions that one director had taken back in real work, the second agent turned 38% into what they wanted (35% when read again), 18% when it did not know their past. Only a quarter of them were taken before the first edit, so sstack now asks it again on the way. It also changed 39% of the decisions they had let stand; where their later messages speak of one of these, they side with the change 85 times and against it 7 times |
| Does it happen by itself, in a session without a command? | Since this version. Before, no session asked the second agent; now 36 of 36 do before they show the list. Of 70 wishes that nobody had said 45 were then on it as the person wants them, 31 without that agent |
| And what it decides while it builds? | In 48 sessions on larger requests the person would have struck 51 of 140 such choices as they were, and 22 after the second agent. Where that one had changed a line, they preferred the new one 30 times and the old one once |
| Does it know what you will want next? | Not your next message: at 120 real moments that stood among its first three guesses 21 times. But of three pieces of work that it proposed at 100 other moments the person asked for 42% in that message or the forty after it, against 25% when it did not know their past and 4% of those meant for another moment. So it proposes three, and begins none |
| Does it know when it is guessing? | While your record is short. With some thirty rulings a pick for which it named one was right in 7 to 9 of 10 cases, one it called a guess in 2 to 5. With hundreds it finds one for most picks, right or wrong, so the second agent now gets every pick |
| Is it better than plain Claude Code when the task is fully written down? | Not that we could show: 36 of 46 tasks of a public benchmark against 38, and 39 of 51 against 36 in a second run, at 3.6 and 1.7 times the cost. That was an early version; today's was not run there |

One model family, small projects, a simulated person who knows what they want, and tests that we wrote. The paper has the
method, failed predictions and the comparison with other stacks in [List, don't judge](docs/paper/intent-study.md).

## The three lines, without sstack

On a small project this is all it takes to be asked before and told after. Put it into your `CLAUDE.md`:

```markdown
- Before the first edit for a request, list the choices it leaves open that I would notice, numbered, each with your pick, and wait for my answer. No such choice: build at once. If I tell you to go on alone, build, and end with that list.
- End with a numbered list of what you decided that I did not agree to: assumptions, limits you added, earlier tests that no longer hold.
- When I state a rule that will still hold after this request, write it into RULES.md in general words before you build. Read RULES.md before you change behaviour: it wins over existing code.
```

sstack is for what sentences cannot promise: a change is not done before a test has failed without it, a number on the list can
still be struck next week, and the list is there when a backlog was worked through and nobody was watching. For one small change that you can
describe completely you need neither: plain Claude Code does as well for a fifth to three fifths of the cost.

## Install

You need Claude Code with plugin support, Python 3.11 or later on `PATH` as `python3`, and a git repository. Inside Claude
Code, at the root of your project:

```text
/plugin marketplace add sbeeredd04/software-factory
/plugin install factory@software-factory
/factory:setup
```

If `/factory:setup` is not known yet, run `/reload-plugins` first. Setup finds your test and lint commands, creates
`.factory/`, adds permission rules to `.claude/settings.json` and commits its own files, once, on the branch you are on. It
never pushes.

`/plugin install` enables a plugin for you in every project on this machine, and the plugin's guard then works in every
project too, also where you never ran setup: it refuses force pushes, commits and pushes on the default branch, and `rm -rf` outside the
repository. To keep it to one project, install with `--scope project` or `--scope local`: see [INSTALL.md](INSTALL.md).

Optional modules: `factory-design` (design review; the loop runs its clean-up of generated code before verify),
`factory-ship` (says ship or hold, with the evidence) and `factory-bugs` (turns a report into an issue with a failing check).

## Use

In a project that is set up, ask for what you want. To have it built as a ticket, with the gate and the record:

```text
/factory:start add a --version flag to the CLI that prints the package version
```

`/factory:start what's running?` gives the status, and `/factory:start pick up the next ticket` works through the backlog.

To keep work on one existing ticket, say “Stay on receipts and its prerequisites.” In this branch
`factory next --ticket receipts` checks that part of the queue and reports a blocker when nothing
there can proceed. Repeat the same ticket ID after a handoff. This is a read-only choice for one
call. The ordinary queue and unattended scheduler keep their usual order.

What happens to a ticket:

1. **Begin.** The ask is stored word for word. The run works on the feature branch you are on, or gets one of its own,
   `factory/<ticket>`. When the last ticket's verified work is not merged yet, the new branch starts from it. The run also
   gets a lane: `fast` (edit, verify, seal), `full` (a plan and frozen examples first) or `high` (stops for you before it builds).
2. **Say it back,** and wait for you when something is open.
3. **Build and verify.** The new tests run on the code before and after the change. The examples of every finished ticket run
   too, the tests of each feature the changed files reach, and the whole suite when it ends within a minute. The size of the diff and the paths it touches set the risk tier; above `low` fresh agents
   review it, and what they prove with a test holds it up until it is repaired. They are three at a time for the first version;
   `side_by_side = false` under `[review]` in `overrides.toml` makes it one.
4. **Seal.** The report lists what was decided, by number. Without a remote the work stays on its branch. With one the agent opens a pull request, into
   `dev` when the remote has it, else into the default branch. **It does not merge.** Only parallel lanes merge, into the integration branch, and an unattended
   run only when you grant it.
5. **Go on** with the next ticket. A run that needs a decision from you parks with one question, a recommendation and the evidence.

Unattended sessions never wait: they park only for an action that is yours alone (a deploy, deleted data, a force push, secrets, spending over
the cap), a high-risk change, or a conflict with one of your principles. Everything else is decided on the narrowest reading and listed.

## Commands

Core plugin, `factory`:

| Skill | What it does |
| --- | --- |
| `/factory:start` | The single entry: build an ask, pick up the next ticket, or report status |
| `/factory:setup` | Set up, check and repair the project; record test and lint commands |
| `/factory:intake` | Turn an ask into a ticket with frozen acceptance examples |
| `/factory:loop` | Drive one ticket through its lane to a sealed run, then continue |
| `/factory:principles` | Capture and change the project's principles in the intent record |
| `/factory:stack` | Split verified work into stacked pull requests and keep them current |
| `/factory:improve` | Ask for sstack improve to assess repeated failures or a new capability and propose up to three changes |
| `/factory:help` | Read the repo, answer plain asks and route them; hand build work to `start` |
| `/factory:audit` | Read-only audits (setup, harness, instructions, comments, docs, dead code) with cited reports |

Modules:

| Plugin | Skills | What it adds |
| --- | --- | --- |
| `factory-design` | `design`, `smell-audit`, `refactor`, `pattern-judgment`, `unslop` | Code-slop cleanup and design review; the loop runs `unslop` before verify when installed |
| `factory-ship` | `check` | Says ship or hold for a change, with the evidence |
| `factory-bugs` | `report` | Turns a bug report into a reproducible issue with a failing check |

You rarely call a skill by name: describe what you want and Claude Code picks the skill. The
kernel CLI, `factory`, is on the agent's `PATH` while the plugin is enabled. Every command
prints one JSON object; the full table is in [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md#kernel-cli).

## What it keeps, and where

- **In your repository:** `.factory/overrides.toml` (your settings; updates never rewrite it), `.factory/intent/` (rules, principles and
  decisions, an append-only log), `.factory/tickets/` (each ask in your words, with its examples). Read a ticket before you push it to a public repository.
- **On this machine only:** run records, claims and caches (`runs/`, `cache/`, `autopilot/`; git ignores them).
- **Yours alone:** `.factory/authority.toml`. What an unattended run may do, and the branch work goes into. The agent cannot write it.
- To leave the first message as Claude Code would write it, set `say_back = false` under `[session]` in `overrides.toml`. It is off by
  itself in `claude -p` and when `FACTORY_UNATTENDED=1` is set.

## Status

Version 1.1.0-rc.7 is a release candidate. [`scripts/check.sh`](scripts/check.sh) and CI check the kernel's test suite, every skill against
[docs/SKILL-STANDARD.md](docs/SKILL-STANDARD.md), and the plugin manifests.

Not yet verified:

- An install from this marketplace into a fresh project, and `claude plugin validate`.
- The say-back sentence in a live Claude Code session: our runs gave the model the line that the hook prints, the hook itself was not in the loop.
- A whole ticket without one permission prompt.
- The behaviour evals under `plugins/*/evals/`. Of the 27 trigger evals of the core plugin 25 ran on 2026-12-15 and all passed; those of the modules have not been run.
- Everything above with a second model family, a large codebase or a second director.

Known limit: the `factory` plugin ships a `bin/` directory, and claude.ai and Cowork do not install plugins that have one. Use it in Claude Code.

## Learn more

- [Working paper](docs/paper/README.md) and [reproduction guide](docs/paper/research/README.md)
- [sstack watch](docs/watch/README.md) tracks Claude Code, Codex and Cursor changes.
- [sstack improve](plugins/factory/skills/improve/SKILL.md) assesses possible changes to the workflow.
  The read-only command `plugins/factory/bin/sstack --project DIR improve` lists repeated failed checks
  and active lesson IDs in a configured project. Add `--brief` for two examples and a comparison
  per lead. The loop can flag a repeat after a difficult ticket without starting a retrospective.
  Use [a paired trial](plugins/factory/skills/improve/references/trial.md) to check a proposed
  change with `improve --trial < comparison.json`. Trials and adoption need separate decisions.
- [INSTALL.md](INSTALL.md): scopes, what setup changes, updates and uninstall
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the binding architecture contract
- [docs/PRINCIPLES.md](docs/PRINCIPLES.md): what the factory upholds
- [CONTRIBUTING.md](CONTRIBUTING.md): how the skills and the kernel are maintained
- [CHANGELOG.md](CHANGELOG.md) and [SECURITY.md](SECURITY.md)

## License

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
