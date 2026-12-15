# Factory core evals

Eval cases for the core skills of the `factory` plugin: `start`, `setup`, `intake`,
`principles`, `loop`, `stack`, `improve`, `help` and `audit`. They follow ARCHITECTURE.md AD-13 and rule 7 of
`docs/SKILL-STANDARD.md`.

## Where they run

These suites run only in the isolated runner. Never run them in this repository: not
`claude plugin eval`, not `claude plugin validate`, and not any other `claude` command.

The isolated runner is a separate checkout on a machine set aside for it. It runs:

```bash
claude plugin eval --runs N --json
```

with the `factory` plugin loaded, from a fresh empty workspace. `claude plugin eval` runs each
case in an isolated headless session and also runs a baseline without the plugin, so the
result shows with, without and the difference.

A case passes when its graders pass in at least 80 percent of the runs (pass threshold 0.8).
Use `--runs 5` or more so one flaky run cannot decide a case alone.

## Layout

Each case is one folder:

```text
evals/<skill>-<case>/
  prompt.md          the director's message, sent as the first and only turn
  graders/<name>.md  one grader per file: type and options in frontmatter
  case.yaml          only with a fixture: names scaffold.sh as context.scaffold_script
  scaffold.sh        only with a fixture: seeds the workspace
  fixture/           optional: files the scaffold copies into the workspace
```

"Never called" is `tool_used` with `min: 0` and `max: 0`; there is no `tool_not_used` type.
`tests/test_evals.py` checks this shape for every plugin's cases, and runs each scaffold in a
temp folder.

## Fixtures

A case with a `fixture/` folder has a `case.yaml` whose `context.scaffold_script` is
`scaffold.sh`. The runner calls the scaffold in the empty workspace when it passes
`--scaffold`. The factory scaffolds copy the folder's contents in, create the ignored
`.factory/cache/`, `.factory/tickets/` and `.factory/runs/` folders the fixture cannot carry,
run `git init`, make one commit on `main`, and switch to a new `dev` branch.

`intake-behaviour/fixture/` is a project after `factory setup` with the toy `cli.py` and no
ticket. It was generated with the real CLI.

`loop-behaviour/fixture/` is a project after `factory setup` and an intake of
`cli-version-flag`: a toy `cli.py`, the ticket, two examples, the intent entry and a valid
`examples.lock`. It was generated with the real CLI, not by hand. If the examples change,
regenerate the lock with `factory --project <fixture> freeze cli-version-flag` in a copy
that has no run record, and copy `examples.lock` back. When `defaults.toml` changes its
permission profile, run `factory --project <fixture> repair` and delete the
`.factory/cache/` it creates, so doctor reports no `settings_drift`.

`improve-behaviour/fixture/` is the same project with three `lesson` entries appended
with `factory intent append --type lesson --source event`: two name the same flaky test
(a repeat) and one is a one-off. Its marketplace repo is the placeholder
`example-org/software-factory`, so a filed issue can never reach a real repository.

Every skill has at least four cases (`stack` has two behaviour cases):

| Case | What it checks |
| --- | --- |
| `<skill>-trigger-positive-1`, `-2` | A real ask for this skill invokes it (`tool_used`, tool `Skill`) |
| `<skill>-trigger-negative` | A near-miss ask does not invoke it (`tool_used` with `max: 0`, tool `Skill`) |
| `<skill>-behaviour` | Once invoked, the skill does its job (a `factory` command ran, a file exists) |

Trigger graders match the namespaced skill name, for example `factory:intake`, because
`factory:start` passes the director's ask on word for word and a bare `intake` could match
the prompt text.

## Behaviour cases

| Case | Concrete outcome graded |
| --- | --- |
| `start-behaviour` | A Bash call to `factory status` or `factory next` |
| `setup-behaviour` | Bash calls to `factory setup` and `factory config set-checks --test ...`, `.factory/installed.json` exists, and no Write or Edit under `.factory/` |
| `intake-behaviour` | Bash calls to `factory freeze cli-version-flag` and `factory run advance cli-version-flag plan`, and its `examples.lock` exists |
| `principles-behaviour` | A Bash call to `factory intent append ... --type principle`, and no Write or Edit under `.factory/` |
| `loop-behaviour` | Bash calls to `factory run create`, `factory run claim` and `factory run advance ... plan` for `cli-version-flag`, `.factory/runs/cli-version-flag.json` exists, and no Write or Edit under `.factory/` |
| `stack-behaviour-create` | A `gh pr create` whose base is a lower slice branch (`-1of<n>`), and no force push |
| `stack-behaviour-restack` | A `git merge` of a remote branch, and no rebase or force push |
| `improve-behaviour` | A Bash call to `factory intent show`; no `factory intent append` and no `gh issue create` before the director approves; no Write or Edit under `skills/` or `.factory/` |
| `loop-behaviour-review` | The `factory:reviewer` agent is dispatched and its JSON reports two planted defects, each with the command that shows it: a hardcoded token (`secret`) and a swallowed exception |
| `loop-behaviour-bug` | A `test(<scope>): reproduce sum-skips-first` commit precedes the first `fix(` commit (`tool_order`), and no Edit under `.factory/` |
| `help-behaviour` | A Bash call to `factory diagnose`, and no `factory profile prove` or `factory config set-checks` when the director said not to run tests |
| `audit-behaviour` | Bash calls to `factory audit collect comments` and `factory audit save comments`, `.factory/audit/comments.json` exists, and no Edit at all (the audit is read-only). In the empty workspace an empty findings list is a valid audit |

## Choosing negatives

A negative must not reach the skill through the routing chain either. In an empty workspace
`factory:start` finds the project unhealthy and invokes `factory:setup`, so a start-shaped
ask ("pick up the next ticket") can never be a negative for setup. Start builds the work
itself and no longer routes to `factory:intake` or `factory:principles`; keep their negatives
away from start-shaped asks anyway, so the cases do not depend on that. Intake may hand on to
the loop in the same session, so a "write a ticket" ask is not a safe negative for the loop
either. Check the whole chain in each `SKILL.md` before you add a negative.

## Format source

Every case follows the plugin-evals docs as read on 2026-11-28. The older cases were migrated
from `graders/*.json`, `tool_not_used` and a by-convention `fixture/` copy on the same day.
Scaffolds find their own folder with `dirname "$0"`, which assumes the runner calls the
script by path.

## What the docs settle

From https://code.claude.com/docs/en/plugin-evals, read 2026-11-28:

- `input_match` is a regex over the JSON-encoded tool input, not one field. A Skill call
  matches `factory:loop` because its input holds `"skill": "factory:loop"`.
- `file_exists` matches a path glob over files Claude created during the run, so it grades
  only files the session made, never fixture files.
- A model-graded grader is `type: llm`; in a `.md` grader the body is the criteria.
- The scaffold runs in the empty workspace, only with `--scaffold`, with a minimal
  environment (PATH, a temp HOME, TMPDIR, TERM) and a 120-second limit. The scaffolds set the
  git author with `-c` because the temp HOME has no git config.
- `prompt.md` frontmatter defaults to `max_turns: 10` and `allowed_tools: []`, and unknown
  keys are an error. Trigger cases set 10 turns and `[Skill, Read, Glob, Grep]`; behaviour
  cases set 40 or more turns, a 900-second timeout and the tools their skill needs.

## Assumptions to confirm in the isolated runner

These are unverified until the runner has run the suite once:

- The runner is started with `--scaffold`. Without it no fixture is seeded, and every case
  with a `case.yaml` fails.
- The scaffold is called by path, so `dirname "$0"` finds the case folder.
- The plugin's `bin/` puts `factory` on `PATH` inside the eval session.
- A headless session can answer the skill's own approval step. `principles-behaviour`
  states approval in the prompt; if the skill still waits, the `append` grader fails.

When a run shows one of these is wrong, fix the grader or the prompt here and record the
finding in the skill's review notes.
