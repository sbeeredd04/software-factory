# Phase 1 design: lean factory and harness fixes

Docs only. Nothing in this file is built, and nothing here is a run. The exit below is the
one the post-mortem registered. The binding behaviour until this is built is still
[SPINE.md](../factory-v2/SPINE.md).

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

### One command per Bash call

The prose is already gone from the seven core skills and from `agents/verifier.md`. That
deletion is its own commit, so it can be dropped without dropping this draft. Phase 1 does
not put the sentence back.

The replacement is still unbuilt: an allow rule or a hook. The prose was not that hook.
Nothing checked it, agents ignored it on task work, and it only split factory calls.

## Harness

All of this is a change to `bench/swe-pro/arms.py` and the plugin hooks, made when Phase 1
is built. This draft does not edit them.

In `_claude_env`, for both arms:

- `CLAUDE_CODE_DISABLE_BACKGROUND_TASKS=1`. Subagents start in the background by default.
  In `-p`, Claude waits only on its own judgment. This variable forces the wait. The
  SWE-Pro factory arm resumed from a notification in 33 of 47 trials, against 9 of 47 for
  baseline. The losses tracked the turn ending while work was still running. The verifier
  being asynchronous was not, by itself, the cause.
- `BASH_DEFAULT_TIMEOUT_MS` raised above the default. A foreground Bash call that hits its
  timeout moves to the background, and `-p` may then exit. The number is chosen on the
  runner before the run, high enough that a cold build stays in the foreground, and written
  into the trial's `bench-meta.json`. This draft does not pick the number.
- A Stop hook that returns `decision: block` while `background_tasks` is non-empty. The
  platform caps blocks (`CLAUDE_CODE_STOP_HOOK_BLOCK_CAP`, default 8). Whether Stop fires
  in `-p` is not documented. The run records whether the hook fired. A run where it never
  fires has not met the exit below.
- Native amd64 when the host is amd64. HARD-51 ran amd64 images under emulation. A cold Go
  build in that setting ran long enough, in the background, that the session ended with
  nothing verified. Emulation stays a named variable until a native run exists.

## Run plan

No run is started from this repository. The isolated runner is the only place a trial
starts, and only with the owner's say-so.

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
repository, repositories in task-id order, stop at six. This draft has not been approved
as a registered sample. Swap any of them before a run.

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
