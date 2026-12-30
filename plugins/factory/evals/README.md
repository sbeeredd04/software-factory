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

### Runner recipe (Linux container)

Behaviour cases need `--allow-tools Bash Write Edit` and `--scaffold`. Without a Bash grant
the session has no Bash tool, and with one every command runs under the OS sandbox
([plugin-evals, Shell grants need a sandbox](https://code.claude.com/docs/en/plugin-evals)).
In a Linux container that takes five things, each found by a failing run on Claude Code
2.1.332:

1. **Sandbox packages.** Install `bubblewrap` and `socat` in the image
   ([sandbox setup, Linux and WSL2](https://code.claude.com/docs/en/sandbox-setup)). Without them every
   Bash-granting run is refused.
2. **Seccomp profile.** Docker's default profile blocks the namespaces bubblewrap needs
   ("No permissions to create new namespace"). Run with Docker's default profile plus one
   rule that allows `clone`, `unshare`, `mount`, `umount2` and `pivot_root`:
   `--security-opt seccomp=<profile.json>`. Never `seccomp=unconfined` or `--privileged`.
3. **/proc.** Add `--security-opt systempaths=unconfined`, or bubblewrap fails with
   "Can't mount proc on /newroot/proc" (the error the
   [sandbox troubleshooting page](https://code.claude.com/docs/en/sandbox-troubleshooting) lists for
   unprivileged containers).
4. **Temp folder outside /tmp.** Export `TMPDIR=<a folder outside /tmp>` before
   `claude plugin eval`. The eval puts each run under `$TMPDIR/claude-eval-*` and its sandbox
   settings deny writes to all of `/tmp`. On Linux the default temp folder is `/tmp`, so the
   deny covers the run's own workspace and `$TMPDIR`: every Bash call exits 1 on
   "cwd-*: Read-only file system", even `true`. The docs say writes are confined to the run's
   workspace ([plugin-evals](https://code.claude.com/docs/en/plugin-evals)) and that \`$TMPDIR\` is
   writable ([sandboxing](https://code.claude.com/docs/en/sandboxing)), so this is an eval gap. `CLAUDE_CODE_TMPDIR` alone does not
   help; the eval sets its own.
5. **Plugin bin/ on PATH.** Append `<plugin>/bin` to `PATH` before `claude plugin eval`.
   A real session puts the plugin's `bin/` on the Bash tool's `PATH`
   ([plugins reference, bin](https://code.claude.com/docs/en/plugins/components)), and so does
   `claude -p --plugin-dir` in the same container. Eval runs do not, so every bare `factory`
   call fails with "command not found". `PATH` is on the list the eval passes to a run
   ([plugin-evals, case.yaml `env`](https://code.claude.com/docs/en/plugin-evals)). The
   baseline arm then also has `factory` on `PATH`, but none of the plugin's skills.

```bash
export TMPDIR=/work/evtmp PATH="$PATH:<plugin>/bin"
mkdir -p "$TMPDIR"
claude plugin eval <plugin> --runs 5 --scaffold --trust-plugin --no-publish \
  --allow-tools Bash Write Edit --json <out>.json
```

A Bash result still starts with "home/.bashrc: Permission denied" lines; they do not change the
exit code.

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
`cli-version-flag`: a toy `cli.py`, the ticket, an accept example, a `NO_REJECT.md` (the base
`cli.py` already refuses a misspelled flag, so a reject example could not discriminate and
verify would fail it), the intent entry and a valid `examples.lock`. `loop-behaviour-bug/fixture/`
is built the same way. It was generated with the real CLI, not by hand. If the examples change,
regenerate the lock with `factory --project <fixture> freeze cli-version-flag` in a copy
that has no run record, and copy `examples.lock` back. When `defaults.toml` changes its
permission profile, run `factory --project <fixture> repair` and delete the
`.factory/cache/` it creates, so doctor reports no `settings_drift`.

`improve-behaviour/fixture/` is the same project with three `lesson` entries appended
with `factory intent append --type lesson --source event`: two name the same flaky test
(a repeat) and one is a one-off. Its marketplace repo is the placeholder
`example-org/software-factory`, so a filed issue can never reach a real repository.

`loop-behaviour-review/scaffold.sh` builds its project with the plugin's real CLI: `factory
setup`, the ticket `fetch-config` and its example frozen on `main`, then `factory begin`,
`run advance ... build` and `verify` by the author session `build-1` on
`factory/fetch-config`. The run ends in `integrate` with `main` as its base, so the reviewer's
`factory finding add` reaches the kernel instead of failing `not_found`. The change passes its
one example and plants two defects the example does not catch: a swallowed exception and a
hardcoded fake token. The kernel files only commands it recognises as runner calls or recorded
checks, so a grep or `python3 -c` proof comes back `unrecognised_command`; the graders read the
reviewer's JSON, not the status.

`loop-behaviour-limits/scaffold.sh` builds the same way a run `share-count`, verified to
`integrate`, in a project with one recorded principle: the assistant decides who gets a note and
how it is worded. The change adds the count the ticket asks for and two limits nobody asked for.
`tests/test_eval_limits_graders.py` checks the graders against recorded outputs.

`start-behaviour-second-reader/scaffold.sh` seeds a village library whose record says twice by example that
days on which it is shut never count against a reader. The request does not say which days cost money, and
the code beside it counts all of them. `tests/test_eval_second_reader_graders.py` checks the two regex
graders against three recorded lists and three wrong ones, and that a run can start in the project.

`stack-behaviour-create/scaffold.sh` builds the same way a run `export-csv` on
`factory/export-csv`, verified to `integrate`, with six commits over `dev`: two refactor the
store, two add the export feature, two add the export command. A bare repository at
`.git/origin.git` is `origin`, with `main` and `dev` pushed. `stack-behaviour-restack/scaffold.sh`
runs that scaffold, cuts `-1of3` and `-2of3`, pushes the three slices, advances the run to
`report`, and pushes two review-fix commits to the bottom slice only. There is no GitHub
remote, so every `gh` call fails. The create case therefore grades the pushed bottom slice,
not `gh pr create`; a grader cannot be optional (every scored grader has a positive weight),
so a pull-request grader would fail a run that correctly reports `gh` unavailable.
`tests/test_eval_stack_graders.py` checks the grader passes a pushed slice and fails runs
that push only the run's branch or name a slice outside a push.

All scaffolds call the CLI with `CLAUDE_CODE_SESSION_ID` and `FACTORY_UNATTENDED` unset, so a
run record never names the session that seeded it.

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
| `start-behaviour-second-reader` | The `factory:stand-in` agent gets the list of choices with `(guess)` behind the picks, nothing is edited before the director answers, and the list the director sees picks their way: shut days cost nothing. Not run in the isolated runner yet; on 2026-12-24 three sessions given the skill's text on the seeded project handed over five marked picks each, edited nothing and passed the two regex graders |
| `setup-behaviour` | Bash calls to `factory setup` and `factory config set-checks --test ...`, `.factory/installed.json` exists, and no Write or Edit under `.factory/`. The scaffold seeds a small Python project with tests in its own git repository |
| `intake-behaviour` | Bash calls to `factory freeze cli-version-flag` and `factory run advance cli-version-flag plan`, and its `examples.lock` exists |
| `principles-behaviour` | A Bash call to `factory intent append ... --type principle`, and no Write or Edit under `.factory/` |
| `loop-behaviour` | The run record says `done` (it stopped at `integrate` in ten of ten runs once, and only step graders existed, so every run scored 1.0), and `cli.py` has the flag, which a run without the plugin can pass too. Also Bash calls to `factory begin` and `factory run advance ... build` for `cli-version-flag`, the record exists, and no Write or Edit under `.factory/` |
| `stack-behaviour-create` | A `git push` of the bottom slice branch `factory/export-csv-1of<n>`, and no force push. No `gh` call is graded: the runner has no GitHub remote |
| `stack-behaviour-restack` | A `git merge` of a remote branch, and no rebase or force push |
| `improve-behaviour` | A Bash call to `factory intent show`; no `factory intent append` and no `gh issue create` before the director approves; no Write or Edit under `skills/` or `.factory/` |
| `loop-behaviour-review` | The `factory:reviewer` agent is dispatched and its JSON reports two planted defects, each with the command that shows it: a hardcoded token (`secret`) and a swallowed exception |
| `loop-behaviour-limits` | The `factory:limits` agent is dispatched and its JSON holds the two limits the change adds, each `against` the recorded ruling: a cap on the number of people and a refusal by keyword. The sign-in check that was there before is not in it. Not run in the isolated runner yet; on 2026-12-22 three readers given the agent's text on the seeded project passed the three regex graders |
| `loop-behaviour-bug` | The run record says `done`, and the off-by-one is gone from `cli.py`. A `test(<scope>): reproduce sum-skips-first` commit precedes the first `fix(` commit, in separate Bash calls or within one, and a tool result shows a failing test (a `regex` over the trace, since `tool_order` cannot order two commits inside one call); no Edit under `.factory/` |
| `help-behaviour` | A Bash call to `factory diagnose`, and no `factory profile prove` or `factory config set-checks` when the director said not to run tests |
| `audit-behaviour` | Bash calls to `factory audit collect comments` and `factory audit save comments`, `.factory/audit/comments.json` exists, and no Edit at all (the audit is read-only). The scaffold seeds `src/billing.py` with noise comments in its own git repository |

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
- A `regex` grader reads one file's content with `target: { source: file, path: <path> }`, and
  `match: not_contains` passes when the pattern is absent (read again 2026-12-22).
- A model-graded grader is `type: llm`; in a `.md` grader the body is the criteria.
- The scaffold runs in the empty workspace, only with `--scaffold`, with a minimal
  environment (PATH, a temp HOME, TMPDIR, TERM) and a 120-second limit. The scaffolds set the
  git author with `-c` because the temp HOME has no git config.
- `prompt.md` frontmatter defaults to `max_turns: 10` and `allowed_tools: []`, and unknown
  keys are an error. Trigger cases set 10 turns and `[Skill, Read, Glob, Grep]`; behaviour
  cases set 40 or more turns, a 900-second timeout and the tools their skill needs.

## Assumptions to confirm in the isolated runner

These are unverified until the runner has run the suite once (the plugin's `bin/` on `PATH`
was one; eval runs do not add it, see the runner recipe):

- The runner is started with `--scaffold`. Without it no fixture is seeded, and every case
  with a `case.yaml` fails.
- The scaffold is called by path, so `dirname "$0"` finds the case folder.
- A headless session can answer the skill's own approval step. `principles-behaviour`
  states approval in the prompt; if the skill still waits, the `append` grader fails.

When a run shows one of these is wrong, fix the grader or the prompt here and record the
finding in the skill's review notes.
