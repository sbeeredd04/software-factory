# sstack

sstack is a set of Claude Code plugins that lets an agent own a codebase while you stay its director. You say what you
want. The agent says back what it would decide for you, builds on a branch of its own, proves the change against the code
as it was before, and ends with a numbered list of what it decided. You strike a line; you do not have to read the diff.

The packages still carry the project's first name: the marketplace is `software-factory`, the core plugin and its command
are `factory`.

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

- **It says your request back.** In a project you have set up, every session with a person starts with one instruction:
  before the first edit, list the choices the request leaves open, each with the agent's pick, and wait. With nothing open
  it builds at once. You need no command for this.
- **It tries to decide as you would.** Before it writes that list it reads everything you have settled in the project. Once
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

## What we measured

| Question | Result |
| --- | --- |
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
method, every experiment that failed, and the comparison with other stacks: [List, don't judge](docs/paper/README.md).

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
| `/factory:improve` | Turn repeated lessons into at most three changes you approve |
| `/factory:help` | Read the repo, answer plain asks and route them; hand build work to `start` (unreleased) |
| `/factory:audit` | Read-only audits (setup, harness, instructions, comments, docs, dead code) with cited reports (unreleased) |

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

Version 1.0.0, in daily development. [`scripts/check.sh`](scripts/check.sh) and CI check the kernel's test suite, every skill against
[docs/SKILL-STANDARD.md](docs/SKILL-STANDARD.md), and the plugin manifests.

Not yet verified:

- An install from this marketplace into a fresh project, and `claude plugin validate`.
- The say-back sentence in a live Claude Code session: our runs gave the model the line that the hook prints, the hook itself was not in the loop.
- A whole ticket without one permission prompt.
- The behaviour evals under `plugins/*/evals/`. Of the 27 trigger evals of the core plugin 25 ran on 2026-12-15 and all passed; those of the modules have not been run.
- Everything above with a second model family, a large codebase or a second director.

Known limit: the `factory` plugin ships a `bin/` directory, and claude.ai and Cowork do not install plugins that have one. Use it in Claude Code.

## Learn more

- [The paper](docs/paper/README.md): what we tested, what failed, and what we may claim
- [INSTALL.md](INSTALL.md): scopes, what setup changes, updates and uninstall
- [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md): the binding architecture contract
- [docs/PRINCIPLES.md](docs/PRINCIPLES.md): what the factory upholds
- [CONTRIBUTING.md](CONTRIBUTING.md): how the skills and the kernel are maintained
- [CHANGELOG.md](CHANGELOG.md) and [SECURITY.md](SECURITY.md)

## License

MIT. See [LICENSE](LICENSE) and [NOTICE.md](NOTICE.md).
