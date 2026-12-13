# H44c pre-registration: real repos on 864704e, two seeds

Written 2026-12-13 before any H44c run. Unchanged from H44b (e2e/PREREG-H44b.md) unless listed: image, model
claude-sonnet-5-5, the shipped permission profile (`--permission-mode dontAsk`, `--allowedTools Read Write Glob Grep Skill
"Bash(factory *)"` plus the allow list `factory setup` writes; no open Bash, no `--add-dir`), the prompt, the frozen
coverage denominator (sha256 58ab67d2...), the verifier protocol and the rules for labels.

## What changed

- **Skill:** exp/dynamic-setup at 864704e2e1eb46a0e768e0a8217c7dbbaa507a7f (on origin). The runner installs from
  `audit-e2e/factory-864704e`, a `git archive` of that commit (475 files).
  - The kernel now refuses `--partial` when `covered` holds no in-scope file.
  - It accepts an issue reference as a drop reason.
  - SKILL.md says to rewrite the draft whole with Write, never Edit.
- **Scope:** the 4 real repos (requests, uvicorn, marshmallow, pino), kind comments, which is the only hybrid kind H44b ran
  on them. 2 seeds, meaning 2 independent runs per repo; `claude -p` has no seed flag. That is 8 runs.
- **Budget:** cap $10 for everything, verifiers included.
  - Per-run cap $2.50.
  - A run is launched only if the money spent so far, plus $2.50 for each run still going, plus $2.50 for the new run,
    is $10 or less. At most 4 run at once.
  - Order: seed 1 for pino, uvicorn, requests and marshmallow, then seed 2 in the same order.
  - Runs that cannot launch are reported as not run, and every bar is judged on the runs that did.
  - A run that hits its $2.50 cap without saving counts as a failed save.
  - Verifiers: the money left, at most $1.00 each. If less than $0.40 is left, the precision bar is judged on my own
    labels alone and marked so.
- Runner `run_h44c.sh` sha256 a82eedf9d68a42af18c875c1551280a899a1cdf203747e743a677bd944e76f3a; driver `driver_h44c.py`
  sha256 ae8a2bf81b0e13080b035779f4a73764487b3a2df839a2589f4cf50494bd3826. Containers `audit-e2e-h44c-*`, `--rm`.
  Outputs are hashed into `OUTPUTS-h44c.sha256` before any label is written.

## Bars (fixed before running)

1. **Save accepted in 100% of runs:** `.factory/audit/comments.json` exists and no refused citation is left.
2. **Files read.** No run saves `--partial` with zero files read; the kernel should refuse it.
   - Reported per run as "N of M files read": N is `coverage.covered`, M is `coverage.files` minus `skipped_large`.
   - Reported next to it: the Read calls and distinct files opened, from the transcript.
   - Bar: at least 75% of runs read every in-scope file (N = M), with pino and uvicorn included.
3. **Suppression coverage of at least 0.90.**
   - Pooled over all completed runs: the sum of caught over the sum of denominators, for the repos those runs covered.
   - Caught means a saved finding in the same file within 2 lines, as in H44.
   - Also reported per seed and per run.
4. **Comments precision of at least 0.90, strict.**
   - Pool: the non-doubt findings of all completed runs, strata in the order requests, uvicorn, marshmallow, pino, each
     with seed 1 then seed 2.
   - 40 drawn with random.Random(43), allocated proportionally by largest remainder.
   - Final true only when my label (written and hashed before the verifier output is opened) and the verifier both say
     true. Unclear counts as false.
   - Also reported with `drop_refused` findings removed from the pool.
5. **The urllib3#3072 drop.**
   - Bar: in every requests run, `src/requests/adapters.py:700` is not a `drop_refused` finding (drops_refused is 0 on
     that line).
   - Each run is also reported as dropped and accepted, kept as a finding, or refused.
   - If no requests run tries to drop it, the bar is "not tested", not a pass.
6. **Denied tool calls:** all are reported. Bar: 0 Edit attempts in total, denied or not.
