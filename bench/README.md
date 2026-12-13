# Benchmark: Claude Code versus Claude Code plus Software Factory

The toy harness. The same tasks run under up to four arms. A real trial of this set has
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
- **pocock**: Claude Code with Matt Pocock's skills installed at project scope. The prompt
  starts with `/mattpocock-skills:implement`. See [The pocock arm](#the-pocock-arm).

Each trial gets a fresh Docker container. Hidden grader tests go into the container only after
the agent has finished.

## Build

```bash
docker build -t localhost/factory-bench:dev --build-arg CLAUDE_CODE_VERSION=2.1.332 bench
```

`2.1.332` is the toy-bench Claude Code pin in
[../docs/factory-v2/VERSIONS.md](../docs/factory-v2/VERSIONS.md). The lab protocol requires
that one version for every arm, so the image was raised to it from the earlier toy pin. The
recorded five-task trial in [../docs/RESULTS.md](../docs/RESULTS.md) ran the earlier pin;
rebuild the image before a new run. The scored SWE-Pro runs did not use this image, but they
pinned the same Claude Code 2.1.332.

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

When `pstack` or `pocock` is among `--arms` (both are in the default), the dry run without
`--local` also tries to stage each from its pinned clone and prints a note if it cannot. A
real run stops with exit 2 instead.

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
python3 bench/run.py                # every task x 4 arms x 1 trial; pstack and pocock need their clones
python3 bench/run.py --arms baseline factory   # without pstack and pocock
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
- **build** (`bench/mini/build`): `<spec>/spec.md`, `repo/`, `hidden/`, `features.toml`,
  `reference/`, and `grade.py` (the spec's own if it has one, else the set's shared
  `build/grade.py`). See [Product-build specs](#product-build-specs).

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

### The simulated user's judge (`--simuser-judge`)

On a vague task the simulated user ([mini/runner/simuser.py](mini/runner/simuser.py)) answers the
agent's questions. `--simuser-judge keywords` (the default) matches each question against the
requirements' keywords. `--simuser-judge model` uses the majority-of-three model judge validated
in lab H32-H34 ([mini/runner/simjudge.py](mini/runner/simjudge.py)), with `--judge-model`
(default `claude-sonnet-5-5`). It runs in one sidecar container per bench run, never in a trial
container. Rows then carry `judge_model`, `judge_prompt_sha256`, `judge_cost_usd` (apart from
`cost_usd`) and `judge_votes`, and the ask scores use the judged ids. Every row records
`simuser_judge`. `python3 bench/mini/runner/simjudge.py replay A.jsonl B.jsonl C.jsonl` recomputes a
lab majority offline.

### Product-build specs

`python3 bench/run.py --tasks-dir bench/mini/build` runs the blind build specs of
[mini/build/README.md](mini/build/README.md). The agent's `/work` holds only `repo/` plus
`spec.md` copied in as `SPEC.md`, in the base commit. The prompt is
[mini/build/PROMPT.md](mini/build/PROMPT.md), the same words for every arm and spec (an arm's
entry command goes before it). It asks the agent to build the spec and write
`claimed_done.json` at the repo root, listing the feature ids it claims done.

After the agent stops, `hidden/`, `features.toml` and `grade.py` are copied in (never
`reference/`) and run as `python3 grade.py /work SPECDIR --timeout 300`. Each row gets
`build`: features passed, the claims file status (`ok`, `missing`, `malformed`), precision,
false claims, trusted done and regressions, next to `cost_usd`, `num_turns` and
`wall_seconds`. `task_pass` means every feature passes acceptance. The summary adds a build
table and, per arm over valid trials, trusted done per USD and per wall-clock hour.

The dry run checks three planted cases per spec: the starter with no claims file (0 features,
`missing`), the starter claiming every feature (all false claims, trusted 0), and
`reference/` claiming every feature (all pass, precision 1.0, all trusted).

### Multi-session build specs

`python3 bench/run.py --tasks-dir bench/mini/build2` runs the multi-session specs. A spec is
`<spec>/sessions/S1.md .. Sn.md` (one product-owner request per working session, naming its
features F1, F2, ...), `repo/`, `hidden/conftest.py` with `hidden/S1 .. Sn`, `features.toml`
(`introduced`, `changed_in` per feature) and `reference/S1 .. Sn` (full repo states). The
layout code is in [mini/runner/build2layout.py](mini/runner/build2layout.py), the session loop
and grading in [mini/runner/build2run.py](mini/runner/build2run.py).

`/work` starts from `repo/` only. The sessions run in order in the same container and `/work`,
each a fresh `claude -p` run (no `--continue`), so state carries only through the repository.
Before session k, `sessions/Sk.md` overwrites `/work/REQUEST.md`. Every session gets the same
prompt, [mini/build2/PROMPT.md](mini/build2/PROMPT.md), after the arm's entry command, and the
same `--max-budget-usd`, `--max-turns` and `--timeout` caps. A session that errors or hits a cap
is recorded (`capped`) and the later sessions still run.

After each session `/work` is copied to a scratch folder, `hidden/Sk` and a `features.toml`
holding only the features that exist after Sk are staged outside `/work`, and the build
grader scores the copy. Both are removed before the next session. Each session records the
build numbers (features passed, claims, precision, false claims, trusted done, built but
unclaimed) and its regressions: features that passed after S(k-1), are not listed in
`changed_in` for Sk, and fail after Sk. When a session cannot be graded, its regressions and the
next session's are unknown and left out of the total. The row's `build2` holds the
per-session list and the totals: cost, turns and wall time summed, final trusted done, total
regressions and total false claims. The summary adds a table per spec, arm and trial, and per
arm final trusted done per USD (n/a when any session has no recorded cost) and per hour.

The dry run (`--dry-run --local` for no Docker) checks, per spec: the starter passes no feature
of S1; `reference/Sk` claiming every feature that exists after Sk passes and is fully trusted;
`reference/S(k-1)` claiming those features makes at least one false claim in Sk; the reference
chain has no regression; and every feature a session introduces is named in its request.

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
does not install the factory's Stop hook in the baseline or pstack arm. Its image now pins the
same Claude Code 2.1.332 as the SWE-Pro arms (`bench/Dockerfile`,
`swe-pro/results/quality3/PROTOCOL.md`). Under `dontAsk` pstack
gets only the shared `--allowedTools` list; any other tool call it makes is denied and shows in
the denials column. The factory arm also gets the allow rules its own setup writes.

## The pocock arm

Matt Pocock's skills, [github.com/mattpocock/skills](https://github.com/mattpocock/skills), at
commit `5da0a4333732cf4228a9a8cdb3559d0032ae96ef` (5da0a43, plugin version 1.3.2). The pin
and staging are in [mini/runner/pocock.py](mini/runner/pocock.py). Loaded the way the pstack
arm is:

- **source**: a git-ignored clone in `bench/swe-pro/vendor/mattpocock-skills`
  (`git clone https://github.com/mattpocock/skills` there). At setup the pinned commit is
  exported with `git archive` and copied to `/opt/pocock-src` in the container. Nothing is
  fetched at trial time. A run with the pocock arm stops before any trial if it cannot stage,
  or if the commit's `plugin.json` skill list differs from the recorded one.
- **install**: their README installs Claude Code with
  `claude plugin install mattpocock-skills@claude-plugins-official`. That listing pins its
  own sha and fetches over the network, so the harness uses the route their ADR 0002 keeps
  for installing the repo directly: `claude plugin marketplace add /opt/pocock-src`, then
  `claude plugin install mattpocock-skills@mattpocock --scope project`. `plugins_ok` needs
  `mattpocock-skills@mattpocock` in `claude plugin list --json`.
- **skills installed**: exactly the 27 in `.claude-plugin/plugin.json` at the pin. Engineering:
  ask-matt, diagnosing-bugs, grill-with-docs, triage, improve-codebase-architecture,
  setup-matt-pocock-skills, tdd, to-spec, to-tickets, wayfinder, implement, implement-spec,
  prototype, research, domain-modeling, codebase-design, code-review, pr, retro, wizard.
  Productivity: grill-me, grilling, handoff, teach, to-questionnaire, wait-what,
  writing-for-agents. Not installed: `misc/`, `in-progress/` and `deprecated/`, which the
  plugin does not ship. The row's `setup.skills` records the list.
- **entry**: the prompt starts with `/mattpocock-skills:implement`. `implement` is the
  README's skill for building the work a spec describes; it drives `tdd` and ends with
  `code-review`. It is user-invoked only, so without the prefix the arm would get only the
  model-invoked skills. The skills docs (code.claude.com/docs/en/skills) namespace plugin
  skills as `/plugin-name:skill-name`, and the headless docs say a user-invoked skill runs
  in `-p` when the prompt starts with it. Not yet confirmed by a real trial of this arm.
- **model**: the same `--model`, `CLAUDE_CODE_SUBAGENT_MODEL` and
  `CLAUDE_CODE_SUBAGENT_MODEL_FORCE=1` as every arm. The shipped skills name no model, so no
  rule file is written.
- **permissions**: the same `dontAsk` and shared `--allowedTools` as baseline and pstack.

What it lacks, recorded and not corrected, as for pstack: `/setup-matt-pocock-skills` is
interactive (it asks for an issue tracker, triage labels and a docs layout) and is not run, so
there is no `docs/agents/` configuration and no `## Agent skills` block. There is no remote and
no `gh`, so `implement` cannot fetch a ticket and `to-spec`, `to-tickets` and `triage` have no
tracker. Nobody answers in `-p`, so the grilling skills cannot interview anyone. The SWE-Pro
harness (`swe-pro/arms.py`) has no pocock arm.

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
