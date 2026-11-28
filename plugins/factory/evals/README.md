# Factory core evals

Eval cases for the core skills of the `factory` plugin: `start`, `setup`, `intake`,
`principles`, `loop`, `stack` and `improve`. They follow SPINE AD-13 and rule 7 of
`docs/factory-v2/SKILL-STANDARD.md`.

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
  prompt.md          the developer's message, sent as the first and only turn
  graders/<name>.json  one grader per file
  fixture/           optional: files the workspace starts with
```

## Fixtures

A case with a `fixture/` folder needs its files in the workspace before the prompt is sent.
The runner copies the folder's contents into the empty workspace, creates
`.factory/cache/` (it is ignored, so the fixture cannot carry it), then runs `git init`,
`git add -A` and `git commit` so the project has a first commit.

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
| `<skill>-trigger-negative` | A near-miss ask does not invoke it (`tool_not_used`, tool `Skill`) |
| `<skill>-behaviour` | Once invoked, the skill does its job (a `factory` command ran, a file exists) |

Trigger graders match the namespaced skill name, for example `factory:intake`, because
`factory:start` passes the developer's ask on word for word and a bare `intake` could match
the prompt text.

## Behaviour cases

| Case | Concrete outcome graded |
| --- | --- |
| `start-behaviour` | A Bash call to `factory doctor` |
| `setup-behaviour` | Bash calls to `factory setup` and `factory config set-checks --test ...`, `.factory/installed.json` exists, and no Write or Edit under `.factory/` |
| `intake-behaviour` | Bash calls to `factory freeze cli-version-flag` and `factory run advance cli-version-flag plan`, and its `examples.lock` exists |
| `principles-behaviour` | A Bash call to `factory intent append ... --type principle`, and no Write or Edit under `.factory/` |
| `loop-behaviour` | Bash calls to `factory run create`, `factory run claim` and `factory run advance ... plan` for `cli-version-flag`, `.factory/runs/cli-version-flag.json` exists, and no Write or Edit under `.factory/` |
| `stack-behaviour-create` | A `gh pr create` whose base is a lower slice branch (`-1of<n>`), and no force push |
| `stack-behaviour-restack` | A `git merge` of a remote branch, and no rebase or force push |
| `improve-behaviour` | A Bash call to `factory intent show`; no `factory intent append` and no `gh issue create` before the developer approves; no Write or Edit under `skills/` or `.factory/` |
| `loop-behaviour-review` | The `factory:reviewer` agent is dispatched and its JSON marks two planted defects blocking: a hardcoded token (`secret`) and a swallowed exception |
| `loop-behaviour-bug` | A `test(<scope>): reproduce sum-skips-first` commit precedes the first `fix(` commit (`tool_order`), and no Edit under `.factory/` |

## Choosing negatives

A negative must not reach the skill through the routing chain either. In an empty workspace
`factory:start` finds the project unhealthy and invokes `factory:setup`, and with no
approved ticket it invokes `factory:intake`. With no principle entries in the intent record
it invokes `factory:principles` once before routing. So a start-shaped ask ("pick up the
next ticket") can never be a negative for setup, intake or principles. Intake may hand on to
the loop in the same session, so a "write a ticket" ask is not a safe negative for the loop
either. Check the whole chain in each `SKILL.md` before you add a negative.

## Two grader formats

The two newest cases, `loop-behaviour-review` and `loop-behaviour-bug`, follow the
plugin-evals docs as read on 2026-11-28: graders are `graders/<name>.md` with the type and
options in frontmatter, "never called" is `tool_used` with `min: 0` and `max: 0` (there is
no `tool_not_used` type), and a fixture is seeded by `case.yaml` `context.scaffold_script`
when the runner passes `--scaffold`. Their scaffold scripts find their own folder with
`dirname "$0"`, which assumes the runner calls the script by path.

The older cases still use `graders/<name>.json` and `tool_not_used`, and rely on the
runner copying `fixture/` by convention. Migrate them to the documented format before the
first isolated run.

## Assumptions to confirm in the isolated runner

These are unverified until the runner has run the suite once:

- The grader keys: `type`, `tool`, `input_match`, and `path` for `file_exists`. They are
  written from the plugin-evals docs summary; check them against the current docs.
- Whether `input_match` is a regex on the whole tool input or on one field.
- Whether a `file_exists` path is relative to the session's workspace.
- Whether one JSON file may hold several graders; here each file holds one.
- Whether the workspace is empty or a git repository with a commit. `intake-behaviour` needs
  a commit for `git rev-parse HEAD`. If the runner cannot seed one, that case fails at the
  base sha step and needs a fixture.
- Whether the runner can seed a case's `fixture/` folder as described under Fixtures. The
  folder name and the seeding steps are this suite's convention, not a documented runner
  feature. `loop-behaviour` cannot pass without it.
- Whether the plugin's `bin/` puts `factory` on `PATH` inside the eval session.
- Whether a headless session can answer the skill's own approval step. `principles-behaviour`
  states approval in the prompt; if the skill still waits, the `append` grader fails.

When a run shows one of these is wrong, fix the grader or the prompt here and record the
finding in the skill's review notes.
