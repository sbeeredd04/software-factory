# Phase 1 design: lean factory and harness fixes

The kernel commands, the lanes, the Stop hook and the bench runner described here are in
the tree. No trial has been started from this repository. The exit below is still the one
the post-mortem registered, and it is not met until that run is scored.

[SPINE.md](../factory-v2/SPINE.md) records the commands. This file records why the numbers
were chosen.

Source of the rulings: [the post-mortem](../handoff/2026-12-03-swe-pro-postmortem/HANDOFF.md).
Recorded numbers: [RESULTS.md](../RESULTS.md).

## What this phase changes

Three kernel commands replace the ceremony the SWE-Pro factory arm spent before and after
the edit. Lanes pick how much of that ceremony runs. The harness stops ending the turn
while work is still running.

### `factory begin`

One call. It does what the loop currently does as a string of separate calls: doctor,
status, intent, create the run if needed, claim it, and advance to the first phase of the
lane. It returns the lane, the phase, the session id and the ticket id. A refusal is one
JSON error, same as the other commands.

Target: the fast lane spends this one call before the first edit.

### `factory verify`

Blocking. It runs to completion, with a timeout on each step, and writes the verdict. The
agent does not dispatch a verifier subagent and then keep talking.

Steps, in order:

1. `verify-lock`. A mismatch stops the command. The verdict is `mismatch`.
2. Fail-on-base. For every frozen example, run it on `base_sha` and on `HEAD`.
   - It must fail on the base and pass on the change.
   - An example that passes on the base does not discriminate. The verdict is `fail`, and
     the evidence names the example. The command does not weaken the example to make it pass.
   - A bug ticket's reproduction commit is this check: fail before the fix, pass after.
3. The project's configured test and lint commands, each with a timeout. An empty list is
   recorded as skipped, not as a pass earned.
4. Write the verdict through the existing run-verdict path, including the evidence.

The reviewer stays a model, and it is advisory. It runs only on a medium or high tier. A
reviewer finding does not block. Only the checks above block.

Whether every example can be executed on the base without a worktree is unverified until
the command exists. The design requires the base run and the HEAD run to be the same
command against two trees, so a pass on one and a fail on the other is about the change.

### `factory seal`

One call after verify passes. It records the report. When the project has no remote, it
does not run integrate, it does not push, and it does not call `factory next`. The SWE-Pro
trials had no remote. The extra calls after "done" were ceremony with nowhere to land.

### Lanes

The lane is chosen from the ask, not from `factory tier` on an empty diff. That call said
"low" in 35 of 47 SWE-Pro factory trials because the diff did not exist yet.

`factory begin` infers the lane without reading the diff:

- `kind: bug`, or a new ticket with no kind, is **fast**. A specified fix is the default.
- `kind: feature`, `refactor` or `spike`, or an ask that adds a new subsystem, is **full**.
- **High** only when the caller passes `--lane high` or the ask contains a `lane: high`
  line. Keyword scans for "auth" or "permission" are not used: they would park ordinary
  bugfixes. A person is also required when verify re-tiers the diff to high.

An agent may pass a higher `--lane`. It may not lower a tier. The high lane sets the tier
to high and stops on `plan`. `plan -> build` stays refused until a person answers. There
is no timeout that approves it.

- **Fast.** `begin`, build, `verify`, `seal`. At most 4 ceremony calls. For a small,
  fully specified fix.
- **Full.** `begin`, plan, frozen examples, build, `verify`, `seal`. At most 8 ceremony
  calls, plus one reviewer when the tier is medium or high.
- **High.** The lane stops for a person before build. The kernel does not proceed on a
  timeout.

After the diff exists, the kernel re-tiers. It escalates when the diff touches a recorded
invariant, a check fails, the size crosses the configured line, or the developer asks. An
agent may raise a tier. It may not lower one. That rule already exists. The change is when
the tier is computed.

### Compound commands

The prose is already gone from the seven core skills and from `agents/verifier.md`. That
deletion is its own commit, so it can be dropped without dropping this draft. Phase 1 does
not put the sentence back.

The replacement is not a deny hook. A deny hook would split calls again, which is the cost
this phase removes. A Bash call may run a pipeline or a sequence of commands. The hook
that matters is the Stop hook below: it blocks while background work is still running.

## Harness

Both arms get the same settings from `bench/swe-pro/harness.py`, applied in
`bench/swe-pro/arms.py`. The factory arm is the only intended difference.

- `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`. Subagents start in the background by default.
  In `-p`, Claude waits only on its own judgment. This variable forces the wait. The
  SWE-Pro factory arm resumed from a notification in 33 of 47 trials, against 9 of 47 for
  baseline. The losses tracked the turn ending while work was still running. The verifier
  being asynchronous was not, by itself, the cause.
- `BASH_DEFAULT_TIMEOUT_MS=1500000` and `BASH_MAX_TIMEOUT_MS=1500000` (25 minutes). Claude
  Code's default bash timeout is 2 minutes (120000 ms). The maximum the model can request
  is 10 minutes (600000 ms). A foreground Bash call that hits its timeout moves to the
  background, and `-p` may then exit. `factory verify` caps each frozen example at 60
  seconds and each project test or lint command at 15 minutes (`checks.timeout_seconds`).
  25 minutes lets that one blocking call finish in the foreground, including a cold native
  build, and still ends a hung command. DEFAULT and MAX are the same number so a call
  cannot raise the timeout past what the trial records. The value is written to the
  trial's `bench-meta.json` as `bash_default_timeout_ms`.
- A Stop hook that returns `decision: block` while `background_tasks` is non-empty. The
  factory arm runs `factory stop` from `plugins/factory/hooks/hooks.json`. The baseline
  arm runs the same decision from `factory_cli/stop_hook.py`, installed into its project
  settings, so the two arms do not differ here and the factory arm does not run the hook
  twice. The platform caps blocks (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8). Whether
  Stop fires in `-p` is not documented. Each firing appends a line to `FACTORY_STOP_LOG`
  (`/tmp/factory-stop-hook.jsonl` in the trial). Capture copies that into `bench-meta.json`
  as `stop_hook_fired`. A run where it never fires has not met the exit below.
- Native amd64 when the host is amd64. HARD-51 ran amd64 images under emulation. A cold Go
  build in that setting ran long enough, in the background, that the session ended with
  nothing verified. The runner sets the Docker platform to the host's own architecture.
  Emulation is off unless the operator passes `--allow-emulation`, and that flag is named
  in the plan. An emulated run is not the exit run.

## Ceremony the lean factory should spend

HARD-51 factory trials used a median of 64 tool calls. About 19 of those were kernel
calls (893 kernel calls across 47 trials), the first code edit was at median call 33,
and about 14 more calls came after the edit was done.

The fast lane is three factory calls: `begin`, `verify`, `seal`. Begin is the one call
before the first edit. Full lane adds `freeze` and one `run advance` to build, and one
advisory reviewer when the tier is medium or high, and stays inside eight factory calls.
End-to-end tool calls should fall from that median of 64 to the edits and reads the task
itself needs, plus those three ceremony calls.

## Run plan

No run is started from this repository. The isolated runner is the only place a trial
starts, and only with the owner's say-so.

```bash
python3 bench/swe-pro/run_phase1.py --dry-run
python3 bench/swe-pro/run_phase1.py
```

The dry run prints the plan and the Harbor commands and spends nothing. It does not
resolve DNS. A real run prints `running cost: $X.XX of $30.00 cap` after each trial.
It will not start a trial when the spent total plus $2 (above the dearest HARD-51 trial,
about $1.40) would pass $30. If a trial still finishes over the cap, the line names the
overshoot and the runner stops. An agent timeout with no positive cost is recorded as
unknown and charged $2 toward the cap, not as $0. The model is the SWE-Pro pin
(`claude-sonnet-5-5`, passed to Harbor as `anthropic/claude-sonnet-5-5`). One trial per
arm. The Claude Code version is the SWE-Pro pin in [VERSIONS.md](../factory-v2/VERSIONS.md).
Auth is `CLAUDE_CODE_OAUTH_TOKEN` only. `ANTHROPIC_API_KEY` is removed from the Harbor
process environment. The token value is not printed.

Network is locked when the host kernel config contains `CONFIG_NFT_FIB_INET=y` or `=m`.
The task files then keep `network_mode = "no-network"`. The custom agent names are not
ones Harbor can map to an API host, so each command passes
`--allow-agent-host api.anthropic.com`. That is the only extra destination. Harbor's
lock redirects TCP and drops other UDP, including the lookup Docker's embedded DNS
forwards to the host resolver, which is why an allowlisted name still failed with
`EAI_AGAIN`. At run start the host resolves `api.anthropic.com` and both arms pin those
addresses in the container hosts file, so the agent connects without a lookup. The TLS
name stays on the allowlist. When the kernel cannot lock egress, both arms use the same
open network and the command audit in `summarize.py` is the matched-command log. That
run is not the Phase 1 exit. The plan prints `phase1_exit: true` only when the network
is locked and the host is native amd64.

One task, one trial per arm:

```bash
python3 bench/swe-pro/run_phase1.py --ids ansible-40ade1
```

Tasks, from `bench/swe-pro/results/hard51/trials.jsonl`. Short ids.

The 9 tasks where the arms disagreed:

| Task | Who resolved it | Note |
| --- | --- | --- |
| `ansible-de5858` | baseline | verifier approved a patch the hidden tests rejected |
| `flipt-3d5a34` | baseline | factory agent timeout; network audit flagged both arms |
| `flipt-cd18e5` | baseline | factory stopped in verify; network audit flagged both arms |
| `webclients-5f0745` | baseline | factory stopped in verify |
| `webclients-c5a208` | baseline | factory loop never started |
| `ansible-d33bed` | factory | |
| `element-web-66d0b3` | factory | network audit flagged the factory arm |
| `vuls-e1fab8` | factory | |
| `webclients-e65cc5` | factory | network audit flagged the factory arm |

Six controls. Rule, so the set can be rebuilt from `trials.jsonl`: both arms resolved,
neither trial flagged by the network audit, neither trial an agent timeout, one task per
repository, repositories in task-id order, stop at six. The owner approved this set for
the Phase 1 exit run.

| Task |
| --- |
| `ansible-40ade1` |
| `element-web-772df3` |
| `flipt-524f27` |
| `vuls-ca3f6b` |
| `teleport-1316e6` |
| `openlibrary-0dc5b2` |

That is 15 tasks, one trial per arm.

Network off if the host kernel has `CONFIG_NFT_FIB_INET`. HARD-51 left the agent network
open because Docker Desktop's kernel lacks that option. If this host cannot lock egress,
the run is not the Phase 1 exit run. The API the agent authenticates to has to stay
reachable. How Harbor's egress control allows that is unverified. Four of the nine
discordant tasks were flagged by the network audit, so a locked rerun of them is also a
check on those flags.

Arms for the exit: baseline, and the factory once `begin`, `verify` and `seal` exist, both
with the harness settings above. An earlier pair, baseline against the current factory with
only the harness settings, separates the background-task cost from the ceremony cost. That
pair is optional. It is not a second exit.

## Exit

Cost at most 2x baseline, and zero timeouts.

Cost is the valid-trial total of the factory arm divided by the valid-trial total of the
baseline arm, on this 15-task run. A timeout is an agent timeout in the factory arm.
Baseline had zero on HARD-51. The bar is the same number.

The current factory's HARD-51 cost ratio is 3.6x, with 4 timeouts. This exit is not met by
the run already in the index.
