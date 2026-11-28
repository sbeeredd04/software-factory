# SWE-bench Pro V2: baseline Claude Code against Claude Code + factory

This harness runs Scale AI's SWE-bench Pro V2 tasks with two arms that differ only in the
factory plugins, and grades every patch on a fresh copy of the task image. The results are
for comparing the two arms. They are **not** comparable with the official locked
leaderboard, for the reasons under Deviations.

## Protocol (fixed before any scored run)

- **Tasks.** A 10-task pilot, run once per arm, then HARD-51 (`v2/hard51_ids.txt`), 3 trials
  per arm. The ids are committed under `results/<run>/ids.txt` before the run starts.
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
  already untracked when the trial started are left out, in both arms.
- **Validity.** A factory trial counts only when the plugins installed and loaded and
  `/factory:start` expanded. Infrastructure failures (Harbor exceptions, OOM, timeouts
  before the agent ran) are rerun, not scored. Invalid trials are reported, not dropped.
- **Statistics.** Resolve rate with a Wilson 95% interval per arm; exact McNemar test on
  (task, attempt) pairs where both trials are valid; cost, tokens, turns and time per arm.
- **Network audit.** Every tool call is scanned for GitHub access, git remote commands and
  package-index fetches (`summarize.py`). Any match is read by a person and reported.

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
.venv/bin/python run_swe_pro.py --ids results/pilot/ids.txt --run pilot --trials 1
.venv/bin/python summarize.py pilot
```

`run_swe_pro.py --dry-run` prints the Harbor commands without running anything. Job output
lands in `jobs/` (git-ignored); `summarize.py` writes the committed summary and per-trial
rows to `results/<run>/`.
