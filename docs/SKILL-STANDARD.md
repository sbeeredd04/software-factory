# Skill authoring standard

How every skill the factory ships is written, checked and reviewed. It serves principle 9
(skills and prompts are the product) and principle 5 (pull, don't push, context). It is the
standard that [ARCHITECTURE.md](ARCHITECTURE.md) AD-12 and AD-13 bind.

A skill passes when two things hold:

1. `python3 scripts/skill_lint.py <plugin-or-skill dir>` reports no errors.
2. A reviewer who did not write the skill ticks every item in the reviewer checklist below.

## Platform facts this standard relies on

These come from the official Claude Code docs.

- Skills follow the Agent Skills open standard. Custom commands are now skills
  (code.claude.com/docs/en/skills).
- The `description` and `when_to_use` fields together are capped at 1,536 characters in the
  skill listing. Text past the cap is cut.
- Descriptions are paid on every request. The skill body loads only when the skill is invoked.
- A listing budget drops skill descriptions when there are too many skills.
- Frontmatter supports `allowed-tools` and `disallowed-tools`, `model`, `effort`,
  `context: fork`, `hooks` and `paths`. `disable-model-invocation` controls who can invoke it.
- Inline shell injection is written `` !`cmd` ``.
- `claude plugin eval` runs eval cases in isolated headless sessions, scores them with
  graders, and compares against a baseline run without the plugin
  (code.claude.com/docs/en/plugin-evals).

Anything else about the platform is unverified until checked against current docs. Say so
in the skill's review notes instead of assuming.

## Rules

### 1. One job per skill

- A skill does one thing a developer can name in a sentence.
- If the description needs "and" to join two unrelated jobs, split the skill.
- Routing between skills belongs to `factory:start` (AD-14), not to each skill. Pending director
  sign-off: `factory:help` also routes plain asks, and hands every build ask to `factory:start`
  unchanged (AD-14 amendment).

### 2. Frontmatter

- `name` is required and equals the skill's folder name.
- Quote any value that contains `: ` or ` #`, or write it as a folded block (`>-`).
  Unquoted, YAML splits or truncates it.
- `description` is required. It opens with what the skill does, in one plain sentence.
  Then it gives the triggers, starting with the words `Use when`, for example:
  `Use when the director says "start", "pick up the next ticket" or "what's next".`
- Put extra trigger phrases in `when_to_use` if you need them. `description` plus
  `when_to_use` stays at or under 1,536 characters. Aim for far less; every character is
  paid on every request.
- Name the cases where the skill should not fire when another skill is easy to confuse with
  it ("Not for ...").
- `allowed-tools` pre-approves the listed tools while the skill runs; it does not restrict
  the others (use `disallowed-tools` for that). List only what the job needs: `Bash(factory *)`
  for factory commands, never bare `Bash`.

### 3. Size and routing

- `SKILL.md` is at most 120 lines in total, frontmatter included.
- The body is a short route: what the job is, the steps in order, and which reference to
  read for each step.
- Step detail lives in `references/<step>.md` inside the skill folder. Tell the agent to
  read a reference only when that step runs.
- Shared material lives once at the plugin level (for example
  `plugins/factory/references/principles.md`). Point to it with a relative path such as
  `../../references/principles.md`. ARCHITECTURE.md establishes `${CLAUDE_PLUGIN_ROOT}` only for hook
  commands; whether it expands inside skill text is unverified, so do not rely on it until
  the isolated runner confirms it. The linter accepts both forms.
- To point to another skill's own procedure, name the skill in the link, for example
  `../loop/references/examples.md`. The path must resolve inside that skill's
  references directory. A local file with the same name cannot satisfy it.
- Every `references/...` path named in `SKILL.md` exists.

### 4. Prose

- Plain words and short sentences. Write to the agent in the second person: "Run",
  "Read", "Stop and report".
- No emojis, no marketing words, no filler ("powerful", "seamless", "simply").
- Say what to do, not what to avoid, unless the trap is real and common.
- Give the reason for a rule in one clause when it is not obvious.

### 5. State changes go through the CLI

- Every change to factory state (`.factory/`) happens through a `factory <command>` call.
  A skill never tells the agent to edit `.factory/` files by hand.
- Read state with `factory status` or the command that owns it, not by guessing paths.
- A corrupt kernel file (for example `installed.json` or `intent/log.jsonl`) is never
  hand-edited, moved or deleted. The skill reports the exact file and the fault, and asks
  the director one decision question.
- One session id serves every `--session` flag in a conversation. `factory:start` takes
  `${CLAUDE_SESSION_ID}` when the platform replaced it, otherwise mints
  `factory-<UTC timestamp>` once, states it, and passes it on. Every other skill uses the id
  it was handed and mints one the same way only when invoked directly with none.

### 6. The agent runs commands itself

- Never tell the agent to ask the director to run a command, and never suggest a
  `! <cmd>` prompt command. If the agent can run it, the agent runs it.
- If a command is denied or blocked, the agent reports what is blocked and what it needs,
  as one focused question (principle 7).
- Every deny reason a skill, hook or command produces says what to do instead, for example
  "work on a branch" or "remove only paths inside the repo".
- Read files with Read. A Bash call may run a pipeline or a sequence of commands. The
  kernel does not split a call, and it does not deny a pipeline. `cat` of a plugin
  reference outside the project can still be denied as a whole
  (code.claude.com/docs/en/permissions).

### 7. Evals

- Each skill has eval cases under its plugin: `plugins/<p>/evals/<case>/prompt.md` plus
  `graders/`.
- Name each case folder after the skill it tests: `<skill>-<what>`, for example
  `start-trigger-positive`. A case may instead name the skill as `<plugin>:<skill>` in one of
  its files.
- Each skill needs at least:
  - a positive trigger case: a prompt that should fire the skill;
  - a negative trigger case: a nearby prompt that should not fire it;
  - a behaviour case: the skill, once fired, does its job correctly.
- Eval suites run only in the isolated runner (AD-13), never inside this repository. The
  exact case and grader format follows the plugin-evals docs at the time of writing; check
  them before adding a grader.

## What the linter checks

`scripts/skill_lint.py` takes plugin directories (with `skills/` or
`.claude-plugin/plugin.json`) or skill directories (with `SKILL.md`). It prints one JSON object, `{"ok", "problems": [{"skill", "code",
"level", "message"}]}`, and exits 1 when any problem has level `error`. Warnings are
reported but do not fail the run. Each message says what to do to fix it.

| Code | Level | Rule | Fix |
| --- | --- | --- | --- |
| `not_found` | error | 3 | Pass a skill folder or a plugin folder |
| `no_skill_md` | error | 3 | Add `SKILL.md` to the folder under `skills/`, or remove it |
| `unreadable` | error | 2 | Make the file readable UTF-8 |
| `frontmatter_invalid` | error | 2 | Open and close a `---` block; quote values with `: ` or ` #` |
| `name_missing`, `description_missing` | error | 2 | Add the field |
| `name_mismatch` | error | 2 | Make `name` equal the folder name |
| `description_too_long` | error | 2 | Cut `description` plus `when_to_use` to 1,536 characters |
| `missing_use_when` | error | 2 | Add the `Use when ...` triggers to `description` |
| `too_long` | error | 3 | Keep the whole file at 120 lines; move detail into references |
| `missing_reference` | error | 3 | Create the reference or fix the path |
| `emoji` | error | 4 | Remove it (checked in `SKILL.md` and `references/`) |
| `asks_to_run` | error | 6 | Run the command yourself, or report what is blocked |

`asks_to_run` matches "ask (or tell, have, get) the user (or developer, director) to run" unless
"never" or "not" comes earlier on the line, and `! <cmd>` prompt-command suggestions. The
`` !`cmd` `` injection form is not flagged.
| `broad_allowed_tools` | warn | 2 | Narrow `Bash` to a pattern such as `Bash(factory *)` |
| `no_eval_cases` | warn | 7 | Add `evals/<skill>-<case>/prompt.md` |

The linter does not judge whether a skill has one job, whether the description triggers
well, or whether the prose is clear. The reviewer does.

## Reviewer checklist

The reviewer did not write the skill. Tick each item or send it back with the item number.

1. The linter passes with no errors, and any warning has a stated reason.
2. The skill does one job. You can say it in one sentence without "and".
3. The description's first sentence says what the skill does in plain words.
4. The triggers start with "Use when" and list the phrases a developer would really type.
5. A nearby skill that is easy to confuse with this one is named in a "Not for ..." clause,
   or there is none.
6. `SKILL.md` reads as a route: steps in order, each pointing to the reference to read.
7. Each reference is read only when its step runs, and holds detail for that step only.
8. Every factory state change goes through a `factory` command.
9. Nothing tells the agent to ask the director to run a command.
10. Every deny or stop message says what to do instead.
11. `allowed-tools` pre-approves only what the job needs; `disallowed-tools` removes what it must not use.
12. The prose is plain, second person, with no emojis, marketing words or filler.
13. Eval cases exist: a positive trigger, a negative trigger and a behaviour case.
14. No personal names, emails, home paths or credentials appear anywhere in the skill.
