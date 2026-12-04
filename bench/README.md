# Benchmark: Claude Code versus Claude Code plus Software Factory

The five-task harness. The same five tasks run under two arms. A real trial of this set has
run; the totals and their limits are in [../docs/RESULTS.md](../docs/RESULTS.md). The
SWE-bench Pro harness is a different protocol, in [swe-pro/README.md](swe-pro/README.md).
Its pass 1 result is also in that index: no pass-rate difference, at 3.6x the cost, factory
4 agent timeouts against 0, pass 1 only, 47 of 51 tasks, 46 valid trials per arm, network
open, not leaderboard-comparable. The baseline rate is possibly contaminated (17 of 94
trials flagged, 7 baseline and 10 factory). Do not quote it as a clean absolute.

- **baseline**: Claude Code on its own.
- **factory**: Claude Code with the `factory` and `factory-design` plugins installed from this
  checkout. The prompt starts with `/factory:start`.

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

It never calls claude and it removes every container it starts. The same checks run locally,
without Docker, with:

```bash
python3 -m pytest bench/test_bench.py -q -p no:cacheprovider
```

## Run

```bash
export CLAUDE_CODE_OAUTH_TOKEN=...  # from `claude setup-token` in your own terminal; or ANTHROPIC_API_KEY
# When both are set, only CLAUDE_CODE_OAUTH_TOKEN is passed in: under `claude -p` the API key
# would otherwise win and bill your API account.
python3 bench/run.py                # 5 tasks x 2 arms x 1 trial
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
