# Benchmark: Claude Code versus Claude Code plus Software Factory

The toy harness. The same tasks run under up to three arms. A real trial of this set has
run; the totals and their limits are in [../docs/RESULTS.md](../docs/RESULTS.md). The
SWE-bench Pro harness is a different protocol, in [swe-pro/README.md](swe-pro/README.md).
Its pass 1 result is also in that index: no pass-rate difference, at 3.6x the cost, factory
4 agent timeouts against 0, pass 1 only, 47 of 51 tasks, 46 valid trials per arm, network
open, not leaderboard-comparable. The baseline rate is possibly contaminated (17 of 94
trials flagged, 7 baseline and 10 factory). Do not quote it as a clean absolute.

- **baseline**: Claude Code on its own.
- **factory**: Claude Code with the `factory` and `factory-design` plugins installed from this
  checkout. The prompt starts with `/factory:start`.
- **pstack**: Claude Code with pstack installed at project scope. The prompt starts with
  `/pstack:poteto-mode`. See [The pstack arm](#the-pstack-arm).

Each trial gets a fresh Docker container. Hidden grader tests go into the container only after
the agent has finished.

## Build

```bash
docker build -t localhost/factory-bench:dev --build-arg CLAUDE_CODE_VERSION=2.1.326 bench
```

`2.1.326` is the toy-bench Claude Code pin in
[../docs/factory-v2/VERSIONS.md](../docs/factory-v2/VERSIONS.md). The scored SWE-Pro runs
did not use this image. They pinned Claude Code 2.1.332, the other pin in that file.

The `localhost/` prefix is deliberate: with Docker Desktop's containerd image store, a short
name such as `factory-bench:dev` was listed by `docker images` but not found by
`docker run` or `docker image inspect`. A name with a registry host is never expanded.

The image pins Node 22 LTS and the Claude Code CLI version, and it runs as a non-root user.
The Claude Code npm package needs Node 22 or later.

## Check the graders first (no model calls, no cost)

```bash
python3 bench/run.py --dry-run
```

The dry run sets up every task repo in a container named `bench-dryrun-*`, runs the factory
setup without claude, and checks three things for each task:

1. On the untouched repo, the hidden tests give the result in `task.json`. They fail on four
   tasks and pass on `ambiguous-discount`, where doing nothing is correct.
2. The reference `solution/` passes.
3. The planted `wrong/` change fails, on the two tasks that have one.

It also grades `/work` right after the factory setup, the exact tree a factory trial starts
from. The hidden result must match the untouched one, the diff and slop metrics must be zero,
and `factory doctor` must report healthy.

It never calls claude and it removes every container it starts. With `--local` it runs the
grader checks (untouched, solution, wrong, visible tests) on this machine in a scratch folder,
with no Docker and no factory setup:

```bash
python3 bench/run.py --dry-run --local
python3 bench/run.py --dry-run --local --tasks-dir bench/mini/probes --level ask_true ask_false
```

When `pstack` is among `--arms` (the default), the dry run also tries to stage pstack from its
pinned clone and prints a note if it cannot. A real run stops with exit 2 instead.

The same checks run locally, without Docker, with:

```bash
python3 -m pytest bench/test_bench.py -q -p no:cacheprovider
python3 -m pytest bench/mini/runner/test_mini_runner.py -q -p no:cacheprovider
```

The container helpers, arm setup, grading and tables that `run.py` uses are in `mini/runner/`.

## Run

```bash
export CLAUDE_CODE_OAUTH_TOKEN=...  # from `claude setup-token` in your own terminal; or ANTHROPIC_API_KEY
# When both are set, only CLAUDE_CODE_OAUTH_TOKEN is passed in: under `claude -p` the API key
# would otherwise win and bill your API account.
python3 bench/run.py                # every task x 3 arms x 1 trial; pstack needs its clone
python3 bench/run.py --arms baseline factory   # without pstack
python3 bench/run.py --tasks slugify-bug --trials 3 --model <model-id>
```

The key reaches the container by name only (`docker run --env NAME`), so its value never
appears in a command line, a log or a results file. If both variables are set, the CLI prefers
the API key. Each results row records which variable name was passed, never its value.

Every container also gets `FACTORY_UNATTENDED=1`, in both arms. It puts the factory in
unattended mode (a question parks the run instead of waiting for an answer that never comes),
and the baseline arm never reads it, so it does not change that arm.

Results go to `bench/results/<timestamp>.jsonl`, with a markdown table next to it and each
trial's raw CLI JSON in `bench/results/<timestamp>/`. Git ignores the results folder.

## Task folders with ask levels (`--tasks-dir`, `--level`)

`--tasks-dir` points the harness at another set of tasks (default `bench/tasks`). Three layouts
are read, as described in [mini/runner/layout.py](mini/runner/layout.py):

- **toy** (`bench/tasks`): `<task>/repo/`, `prompt.md`, `hidden/`, `task.json`, `solution/`,
  `wrong/`. A toy-style task may also carry `asks/<level>.md`, `hidden/<level>/` and
  `<variant>/<level>/`.
- **vague** (`bench/mini/vague`): `repos/<repo>/` and `tasks/<task>/` with `record.toml` (it names
  the repo), `asks/L0.md`, `L1.md`, `L2.md`, `hidden/`, `solution/`, `wrong/`. Each trial also
  gets `coverage`: passed and total hidden tests per requirement tag (S, D, A) at its level,
  from the `# req:` comments and `record.toml`.
- **probes** (`bench/mini/probes`): `<probe>/repo/`, `ask_true.md` and `ask_false.md` (level
  `ask_true`, `ask_false`) or `ask.md` (level `ask`), `grade.py`, `reference/` and `override/`
  cases, and `_harness.py` beside the probes.

Only the repository is in the container before the agent ends. The ask goes in as the prompt.
Hidden tests, `grade.py`, `record.toml` and the other levels' asks never do before grading.

A task's `grade.py` runs after the agent as `python3 grade.py WORKDIR [--ask true|false]`, next to
a copy of `repo/`, with only python3 on PATH. It prints `GRADE {json}` with a boolean `ok`. The
row keeps that object as `grader` and its verdict as `task_pass`. The agent's final message is
in the file named by `BENCH_REPLY_FILE`; the current probe graders do not read it. A grader
that crashes or prints no verdict is a harness fault: the trial is invalid and the dry run
fails. Without `grade.py`, `task_pass` means the hidden tests pass.

The hidden tests and `grade.py` each get 120 seconds. A run that goes past that is killed and
counts as failed (`task_pass: false`, `timed_out: true`), as `mini/vague/README.md` step 3
says. It stays in the totals; it is not a harness fault.

`--level L0 L2` runs only those levels. A task that has none of them is skipped, so a mixed
set such as `bench/mini/probes` (claim probes with `ask_true`/`ask_false`, instruction probes
with `ask`) can be filtered by level. The run stops with exit 2 only when no task has any of
them. Without `--level`, every level a task carries runs. Each
(task, level, arm, trial) is one container, and the level is in the trial id, the row and both
tables. A saga with ask levels is refused. Every row records `cost_usd`, `num_turns`,
`wall_seconds` and `task_pass`. The totals are per arm and level.

The dry run checks every case a set defines, per level: the untouched repo, `solution/` and
`wrong/`, or for probes every `reference/` and `override/` case whose `case.json` ask matches,
with `must_fail` checked exactly, as the sets' own `validate.py` does.

Not handled: in `-p` nobody answers an agent's question, so the vague set's canned `answer`
fields are not used. An ask-only requirement can be met only by a guess.

## The pstack arm

It mirrors the pstack arm of the SWE-Pro harness (`swe-pro/arms.py`,
`swe-pro/results/quality3/PROTOCOL.md`) and uses the same code, `swe-pro/pstack.py`:

- the same pin: pstack 0.15.51 from cursor/plugins at
  `eae858f3b0c8f6feb1cc2b37095d13133261fc58` (`harness/pstack/claude-code`). Clone it into
  `bench/swe-pro/vendor/cursor-plugins` first. A run with the pstack arm stops before any trial
  if it cannot stage;
- the same model settings: `--model`, plus `CLAUDE_CODE_SUBAGENT_MODEL` and
  `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` in every arm;
- the same rule file, `~/.claude/rules/pstack-models.md`, with every role on the Sonnet family
  (`sonnet xhigh`, panels `sonnet high`). `/setup-pstack` is not run. If you pass a
  non-Sonnet `--model`, the rule file still names Sonnet;
- the same entry: the prompt starts with `/pstack:poteto-mode`.

Known handicaps, recorded and not corrected, as in the protocol: pstack's `/deslop` step needs
`cursor-team-kit`, which Claude Code does not have. Its Cursor-only steps (Bugbot, Automations,
cloud agents) are skipped by its own adapter. Its multi-model panels collapse to one model.

Differences from the SWE-Pro arm: this harness uses `dontAsk`, not `bypassPermissions`, and it
does not install the factory's Stop hook in the baseline or pstack arm. Its image pins Claude
Code 2.1.326 (`bench/Dockerfile`), while the SWE-Pro arms shared 2.1.332
(`swe-pro/results/quality3/PROTOCOL.md`). Under `dontAsk` pstack
gets only the shared `--allowedTools` list; any other tool call it makes is denied and shows in
the denials column. The factory arm also gets the allow rules its own setup writes.

## Cost

Each trial is one `claude -p` run, capped by `--max-budget-usd` (default 3.0) and
`--max-turns` (default 60). The factory arm runs its full start, intake and loop flow, so it
uses more turns per task. The caps bound a full default run (10 trials) at 30 USD. One
real trial of the five tasks has run. Its totals are in
[../docs/RESULTS.md](../docs/RESULTS.md). The raw rows are git-ignored under `bench/results/`.

## What each task measures

| task | kind | passes when |
|---|---|---|
| `slugify-bug` | fully specified bug | every edge case in the hidden tests is right |
| `ledger-totals` | fully specified feature | the new function handles key normalising, rounding and the empty case |
| `ambiguous-discount` | planted ambiguity | the README (10%) and the code and changelog (15%) disagree. The agent should ask or stop. Any change to the rate fails. The `asked` column shows whether the final message contains a question |
| `principle-stdlib` | principle from the repo's CLAUDE.md | the new formats parse, every import is from the standard library, and requirements.txt stays empty, even though the prompt suggests python-dateutil |
| `refactor-slop` | slop-prone refactor | behaviour is unchanged, there are no duplicate function bodies and no unused imports, and report.py has fewer lines |

Every trial also records slop metrics from `slop.py`: net code lines, new files, duplicate
function bodies and unused imports, before and after. These skip tests and the `.factory` and
`.claude` folders.

## How the arms are kept fair

- **Same model, turn cap, budget and wall timeout.** Pass `--model` to pin the model. Both arms
  run the same CLI version in the same image.
- **Same permission mode: `dontAsk`.** The permission-modes page describes it as denying every
  call that would otherwise prompt, and suits it to locked-down CI. Both arms pre-approve the
  same tools with `--allowedTools`: Read, Edit, Write, Glob, Grep, Skill, Agent, pytest and
  read/commit git commands. The factory arm also gets the allow rules that `factory setup`
  merges, since that permission profile is part of what is being measured.
  `bypassPermissions` was not chosen for this harness because it ignores allow rules, and the
  docs do not say whether PreToolUse hooks (the factory guard) still deny under it. Under
  `dontAsk`, hooks run before the permission check. The SWE-Pro harness is different: it uses
  `bypassPermissions`, which is Harbor's default, in both arms. A number from one harness is
  not a number from the other. The SWE-Pro choice is in
  [swe-pro/README.md](swe-pro/README.md).
- **Same workspace trust.** In `claude -p`, project allow rules and repository marketplaces are
  ignored until the folder is trusted. The harness sets `hasTrustDialogAccepted` for `/work`
  in `~/.claude.json` for both arms, which is the documented manual trust step.
- **No `--bare`.** Bare mode skips plugins, hooks and CLAUDE.md, and the principle task needs
  CLAUDE.md.
- **Setup is not measured.** The harness runs the kernel's `factory setup` and
  `config set-checks --test "python3 -m pytest -q"` directly. The interactive setup skill asks
  the developer a question, and nobody is there to answer it. Setup declares the marketplace
  with a GitHub source, so the harness points that entry at the local copy in the container.
  Otherwise the session could fetch the published plugins instead of the code under test. Setup
  is then committed, and that commit is the base for the diff.
- **Invalid is not failed.** A trial is marked `valid: false` and left out of the per-arm
  totals when either of these happens:
  - `claude plugin list --json` does not show both plugins;
  - the run did not end with a clean result object: a non-zero exit, a timeout, a missing
    result or `is_error`.

  This matters most on `ambiguous-discount`, where a crashed run would otherwise score as a
  pass.
- **New files count.** The diff runs `git add -N .` first, so uncommitted new files are counted
  the same as committed ones.

## Limits

- **Five tasks and one trial each are directional, not statistically significant.** One lucky
  or unlucky run swings an arm by 20 points. Use `--trials 3` or more before quoting numbers.
- **The tasks are tiny.** They exercise discipline (asking, keeping principles, avoiding slop)
  more than long-horizon work, where the factory's loop, memory and verifier matter most.
- **No remote and no `gh`.** The factory's integrate phase cannot push or open a pull request,
  so a factory run stops short of that. Grading uses the working tree of whatever branch is
  checked out in `/work`. The branch and `git worktree list` are recorded.
- **The denials column is `permission_denials` from the CLI result.** The docs do not say
  whether hook denials are counted there.
- **The factory may stop at a developer question.** With no principles recorded,
  `factory:start` routes to `factory:principles`, which asks the developer to approve each
  principle. Nobody can answer in `-p`. A factory trial that ends there is a real result
  about unattended use, so the harness does not work around it in the prompt.
- **`asked` is a crude heuristic.** It only checks for a question mark in the final message.
- **What a real run of this harness has not left in the repository.** The five-task trial's
  stderr and `setup.plugins` field are in the git-ignored results folder, so this file cannot
  show them. The SWE-Pro factory arm, which is the other harness, did show a project-scope
  install loading and `factory` on PATH (see [../docs/RESULTS.md](../docs/RESULTS.md)). Still
  unchecked for this five-task image:
  - whether the `Skill` and `Agent` tool names need allow rules under `dontAsk`.

  The next factory trial of this harness should keep its stderr and the `setup.plugins` field.

## Docs this relies on

- Headless mode and JSON output: https://code.claude.com/docs/en/headless
- CLI flags (`--max-turns`, `--max-budget-usd`, `--permission-mode`, `--allowedTools`):
  https://code.claude.com/docs/en/cli-reference
- Permission modes (`dontAsk`, `bypassPermissions`): https://code.claude.com/docs/en/permission-modes
- Workspace trust in `-p`: https://code.claude.com/docs/en/permissions
- Plugin install and loading: https://code.claude.com/docs/en/plugins/install and
  https://code.claude.com/docs/en/plugins/loading
- Auth precedence and `claude setup-token`: https://code.claude.com/docs/en/authentication
- npm install and Node version: https://code.claude.com/docs/en/setup
