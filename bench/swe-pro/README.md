# SWE-bench Pro V2: baseline Claude Code against Claude Code + factory

A third arm, `pstack` (Claude Code + pstack, `arms:PstackClaude`), and deterministic patch
quality measures (`quality.py`, blinded review packets in `blind.py`) were added for the
`quality3` run. Its pre-registered protocol is
[results/quality3/PROTOCOL.md](results/quality3/PROTOCOL.md). The pstack arm needs a local
clone of cursor/plugins at the pinned commit:

```bash
git clone --filter=blob:none --no-checkout https://github.com/cursor/plugins vendor/cursor-plugins
git -C vendor/cursor-plugins fetch origin eae858f3b0c8f6feb1cc2b37095d13133261fc58
```

This harness runs Scale AI's SWE-bench Pro V2 tasks with two arms that differ only in the
factory plugins, and grades every patch on a fresh copy of the task image. The results are
for comparing the two arms. They are **not** comparable with the official locked
leaderboard, for the reasons under Deviations.

## Protocol (fixed before any scored run)

- **Tasks.** A 10-task pilot, run once per arm, then HARD-51 (`v2/hard51_ids.txt`) as three
  one-trial passes per arm (`hard51-r1`, `hard51-r2`, `hard51-r3`). All three passes run
  whatever pass 1 shows. The ids are committed under `results/<run>/ids.txt` before the run
  starts.
- **Pinned versions.** Claude Code 2.1.332 and `claude-sonnet-5-5` in both arms, for every
  scored run. Both values are the SWE-Pro pins in `docs/factory-v2/VERSIONS.md`. The
  five-task image pins a different Claude Code version; it is not this harness. Each trial
  records the models it called (`models` in `trials.jsonl`; in the
  smoke runs both arms, factory subagents included, called only `claude-sonnet-5-5`) and the
  commit its plugins and harness came from (`harness_commit` in `bench-meta.json`).
- **Arms.** Both arms run the same Claude Code version, model, permission mode
  (`bypassPermissions`, Harbor's default), and environment preparation, with the prompt on
  stdin as Harbor sends it. Web tools are disabled in both
  (`disable_web_search=true`, which disallows WebFetch and WebSearch).
  - `baseline`: the task's instruction as given.
  - `factory`: the `factory` and `factory-design` plugins installed at project scope from
    the committed tree (`git archive HEAD`), `factory setup` run, and the instruction
    prefixed with `/factory:start `. `FACTORY_UNATTENDED=1` in both arms.
- **Test command.** The factory needs a test command. It gets a generic one per language,
  as a developer would configure it: `python3 -m pytest -q`, `go test ./...` or `npm test`.
  It is never derived from the task's hidden tests.
- **Scoring.** `regrade.py` applies each trial's `agent/model.patch` to a fresh image and
  runs the task's own `tests/test.sh`. That reward is the score. The in-place verifier
  reward is reported beside it as a consistency check. It is expected to disagree when the
  agent commits a change to a test file: `test.sh` resets test files to `HEAD` before it
  applies the hidden test patch, so in place that patch conflicts with the agent's commit,
  while on a fresh image `HEAD` is the task's base, as in the official harness.
- **Patch.** The diff of the final tree against the commit recorded after setup, with
  `.factory/` and `.claude/` excluded. Commits the agent made are included. Files that were
  already untracked when the trial started are excluded by literal pathspec, in both arms.
- **Validity.** Harbor's own error policy decides. An exception whose policy has no valid
  reward (environment or agent setup failed, the install download failed) voids the trial;
  Harbor retries those up to twice (`--max-retries 2`), replacing the failed trial, and one
  that still fails is reported as invalid, not scored. Agent outcomes (timeout, non-zero
  exit, context overflow) are scored from the captured patch like any other trial. A factory
  trial also needs both plugins installed (`plugin list`) and loaded (the session's init
  event). Invalid trials are counted in the summary, not dropped.
- **Analysis.** Primary is intention-to-treat: every valid factory trial counts, whether or
  not the agent used the loop. Secondary, labelled as biased: the factory trials where the
  loop ran (a `factory doctor|run|intent|next` call, an intake or loop skill call, or a run
  record after the trial).
- **Statistics.** Resolve rate with a Wilson 95% interval per arm. The primary test is the
  exact McNemar test on (task, pass) pairs, pairing the valid trial of each arm per task and
  pass. Because the three passes of one task are not independent, a task-level exact sign
  test is reported beside it: per task, the resolve rate over all valid trials in each arm,
  ties dropped. Cost, tokens, turns and time per arm, with turns and time summed over every
  session resumption. The summary also counts the distinct `harness_commit` values seen.
- **Network audit.** Every tool call is scanned for GitHub URLs, git remote commands and
  package-index fetches (`summarize.py`), and each trial records `git remote -v` at setup.
  Any match is read by a person and reported.

## Deviations from the official protocol

- **Agent network is open.** The official tasks lock the agent phase with
  `network_mode = "no-network"`. Harbor's local Docker egress control needs the kernel
  option `CONFIG_NFT_FIB_INET`, which Docker Desktop's kernel lacks, so `run_swe_pro.py`
  copies each task with only the agent phase opened. Both arms get the same network; the
  audit above stands in for the lock.
- **Patch replay.** Scale's `patch_replay.py` maps patches by task name, so with several
  trials per task it grades the first trial's patch each time. `regrade.py` maps them per
  trial directory instead.
- **Install.** The agent install mirrors Scale's `locked_claude_code.py` (native installer,
  no Node, archive.debian.org fallback). A Python 3.11+ is added as `python3.N` in both arms
  when the image has none, because the factory CLI needs it; the project's `python3` is
  untouched.
- **Resources.** One trial at a time, 1 CPU and 4 GB per task as the task files ask, on an
  Apple Silicon Mac running the amd64 images under emulation.

## Running it

```bash
cd bench/swe-pro
python3.12 -m venv .venv && .venv/bin/pip install harbor==0.27.0
git clone --filter=blob:none --sparse https://github.com/scaleapi/SWE-bench_Pro-os vendor/SWE-bench_Pro-os
git -C vendor/SWE-bench_Pro-os sparse-checkout set v2
# auth: CLAUDE_CODE_OAUTH_TOKEN or ANTHROPIC_API_KEY in the shell or the git-ignored ../../.env
.venv/bin/python run_swe_pro.py --ids results/pilot/ids.txt --run pilot --trials 1 --claude-version 2.1.332
.venv/bin/python summarize.py pilot
# HARD-51: three passes, then one combined summary
.venv/bin/python run_swe_pro.py --ids results/hard51/ids.txt --run hard51-r1 --trials 1 --claude-version 2.1.332
.venv/bin/python summarize.py hard51-r1 hard51-r2 hard51-r3 --out hard51
```

Rerunning the same `run_swe_pro.py` command resumes a pass: a job whose trials all have a
regrade reward is skipped, and a void job is moved to `jobs/<run>-void/` and run again. The
runner stops on an authentication, usage-limit or model error, or after three void jobs in a
row, so an outage does not burn through the task list.

`run_swe_pro.py --dry-run` prints the Harbor commands without running anything. Job output
lands in `jobs/` (git-ignored); `summarize.py` writes the committed summary and per-trial
rows to `results/<run>/`.

## Phase 1 exit run

Fifteen tasks (the nine discordant HARD-51 tasks plus six controls), one trial per arm,
baseline against the lean factory. Both arms use the same harness settings
(`CLAUDE_CODE_DISABLE_BACKGROUND_TASKS`, a 25 minute bash timeout, and one Stop hook).
The model is the SWE-Pro pin. The command reads the Claude Code pin from
`docs/factory-v2/VERSIONS.md`. It does not start a trial in `--dry-run`. A real run prints
the running cost after each trial and stops before the next one at $30.

```bash
python3 bench/swe-pro/run_phase1.py --dry-run
python3 bench/swe-pro/run_phase1.py
```

`phase1_exit: true` in the plan means the host kernel can lock egress
(`CONFIG_NFT_FIB_INET`) and the host is native amd64. Otherwise the plan says why this
host is not the exit host. An unlocked host keeps both arms on the same open network and
relies on the command audit. A locked run passes `--allow-agent-host api.anthropic.com`
and pins that name's addresses, resolved on the host at start, into the container hosts
file. Nothing else is opened. `ANTHROPIC_API_KEY` is not passed to Harbor. Details are
in `docs/design/phase-1-lean-factory.md`.

One control task, one trial of each arm:

```bash
python3 bench/swe-pro/run_phase1.py --ids ansible-40ade1
```
