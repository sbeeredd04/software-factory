# H44d pre-registration: chunk fan-out on e75bacf

Written 2026-12-13, before any H44d run. Anything not listed here is unchanged from `e2e/PREREG-H44c.md` and
`e2e/PREREG-H44b.md`: image localhost/factory-bench:dev, model claude-sonnet-5-5 (subagents forced to the same model), the
prompt "Run factory:audit for <kind> and save the report.", the frozen coverage denominator (sha256 58ab67d2...), the held-out
set and labels (FROZEN.txt re-checked: 6 label hashes and repo HEADs match, all repos clean), and the verifier and label
protocol.

## What changed

- **Skill:** exp/dynamic-setup at e75bacf72a13ddf1bfad024b5b91ffff33e20fe8 (on origin). It is installed from
  `audit-e2e/factory-e75bacf`, a `git archive` of that commit (479 files).
  - In hybrid kinds, `audit next` splits the in-scope files into chunks. With more than one chunk, SKILL.md tells the main
    agent to spawn one Agent subagent per chunk. Each subagent saves with `factory audit save <kind> --chunk N`.
  - The final `save` merges the chunks. It keeps the items that hold, lists the others under `rejected`, and keeps the
    drafts so the agent can save again.
  - `--partial` needs at least one whole chunk read.
- **Permission profile:** the shipped profile plus Agent: `--permission-mode dontAsk --allowedTools Read Write Glob Grep
  Skill Agent "Bash(factory *)"` plus the allow list `factory setup` writes. There is no open Bash, no `--add-dir` and no
  Edit.
- **Scope:**
  - Real: the 4 real repos (pino, uvicorn, requests, marshmallow), kind comments (the only hybrid kind H44c ran on them),
    2 seeds (two independent runs; `claude -p` has no seed flag). Cap $5 per run.
  - Held-out: the 6 blind repos x comments, docs and deadcode, 1 seed each (18 runs). Cap $2 per run.
  - 26 runs in all.
- **Budget:** $30 in total.
  - $29 for runs, $1 held back for the verifiers.
  - A run is launched only if the money spent, plus the cap of each run still going, plus its own cap, is at most $29.
    At most 4 run at once.
  - Order: real seed 1 (pino, uvicorn, requests, marshmallow), then the 18 held-out runs, then real seed 2.
  - A run that is not launched is reported as not run. Each bar is judged on the runs that did run, except coverage (bar 4).
  - Verifiers get at most $1 in total. If they cannot run, precision is judged on my own labels and marked so.
  - Whether `--max-budget-usd` counts subagent spend is not documented here. It is measured and reported.
- **Files:**
  - Runner `run_h44d.sh`, sha256 bbc0c628b6d2317e036b4396853a09a2c953e0f59809e49f13809c31a79d888f.
  - Driver `driver_h44d.py`, sha256 4739ba0d9751c6e54ddb8a5c7c7a4b4a44be8313517180efe7f193a142defcc1.
  - Containers are named `audit-e2e-h44d-*` and started with `--rm`.
  - Each run's subagent transcripts (`~/.claude/projects`) and `.factory/audit/` are copied out. Outputs are hashed into
    `OUTPUTS-h44d.sha256` before any label is written.

## Canary, infrastructure failures and skipped runs

- **Canary.** Real pino seed 1 runs first, alone. It counts as that cell's real run, not as a smoke test. Before the other 25
  runs launch, I check four things on it:
  - whether `total_cost_usd` includes subagent spend (compared with the usage in the subagent transcripts);
  - where subagent tool calls and denials appear;
  - the report field names;
  - whether `.factory/audit/` holds the stored chunks.
  If `total_cost_usd` leaves out subagent spend, the driver is changed to add it, and that change is reported. Only the
  measurement (analyzer and driver spend counting) may change after the canary. The profile, prompt, caps and bars may not.
- **Infrastructure failure.** A setup failure (runner exit before `claude` starts) or an API error (rate limit, overload,
  5xx) that ends a run before any `audit save` call gets one rerun. Both attempts are reported. A rerun that fails again
  counts against bar 2.
- **Seed-2 arithmetic.** Eight real runs at $5 reserve $40 against $29, so seed 2 fits only if runs come in under their caps.
  Seed-2 runs that the budget rule skips (marshmallow first) are reported as not run. They come out of the bar-3
  denominator and the coverage pool.

## Bars (fixed before running)

1. **Fan-out works.**
   - In every run whose `audit next` reports more than one chunk, at least one chunk subagent runs
     `factory audit save <kind> --chunk N` and the kernel accepts it.
   - Recorded per run: chunks, subagents spawned, chunk saves accepted and refused, the subagents' tool calls by name, and
     every permission denial inside subagents (from `permission_denials` and from denied tool results in the subagent
     transcripts).
   - Also reported: whether Agent in `--allowedTools` and the subagents' inherited permissions let the subagents run
     `factory`, Read and Write without a denial. This is the open docs question; the result is an observation, not a pass
     or fail.
   - A run with more than one chunk whose main agent reads the chunks itself, with no accepted chunk save, fails this bar.
2. **Save completes in 100% of runs** (all 26, real and held-out). The final `audit save` produces
   `.factory/audit/<kind>.json`, either complete or `--partial` with at least one whole chunk read.
3. **Files read.** At least 75% of real-repo runs (8 planned) read every in-scope file, with pino and uvicorn included.
   - Read every file means `coverage.covered` = `coverage.files` - `skipped_large` and the report is not partial.
   - Each run is reported as "N of M files read".
4. **Suppression coverage of at least 0.90.**
   - Pooled over the real runs that ran: caught over the frozen denominator.
   - A real run that ran without saving counts as 0 caught.
   - Caught means a saved finding in the same file within 2 lines.
   - Also reported per run.
5. **Comments precision of at least 0.90, strict.**
   - Pool: the non-doubt findings of the saved real runs, in strata ordered repo (requests, uvicorn, marshmallow, pino),
     then seed (1 before 2).
   - 40 are drawn with random.Random(43), allocated proportionally by largest remainder.
   - A finding is final true only when my label (written and hashed before any verifier output is opened) and the read-only
     verifier both say true. Unclear counts as false.
   - Also reported without `drop_refused` findings.
6. **Held-out blind recall of at least 0.85 per kind** (comments, docs, deadcode).
   - Scored with `audit-blind2/score.py --raw`, tag `e2e-h44d`.
   - Findings in files that `factory setup` wrote are excluded, as in H44b. Doubt findings are scored separately, as before.
7. **Rejected and unjudged.**
   - Reported per run: the `rejected` item count in the final save output and report.
   - Also reported as a separate line: the runs where candidates were left unjudged (unjudged items under `rejected`,
     `complete: false`).
   - Bar: 0 such runs.
- **Also reported, with no bar:** Edit attempts, every denial in the main agent, non-factory Bash, cost, time, and the urllib3#3072
  drop on `src/requests/adapters.py:700`.

## Addendum: follow-up run on 1bf7dd7 (written before it runs)

The 26 H44d runs had finished on e75bacf when exp/dynamic-setup moved to 1bf7dd7, so H44d keeps e75bacf and adds one
follow-up run.

- **Snapshot:** git archive of 1bf7dd79bdea2ed5784e701bda8eb0a238cbf9b8. Its `factory setup` writes
  `Edit(/.factory/audit/drafts/**)` into the settings allow list, and the audit skill adds `disallowed-tools: Edit`.
- **Run:** real uvicorn comments, seed 1 (13 chunks in H44d), budget $5, script `run_h44d_f.sh`.
- **Profile:** the settings file that `factory setup` writes, permission mode dontAsk. On the command line,
  `--allowedTools` lists only Read, Glob, Grep and Skill. Write, Agent and `Bash(factory *)` are not on the command line.
  So Write can come only from the settings Edit rule, and Agent only from the skill's allowed-tools.
- **Harness settings:**
  - `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, so `claude -p` does not stop waiting for background subagents after 10 minutes.
  - `BASH_DEFAULT_TIMEOUT_MS=2400000` and `BASH_MAX_TIMEOUT_MS=2400000`.
  - The outer timeout stays at 2400 s.
- **Reported (observations, no bar):**
  1. Whether chunk subagents wrote their drafts without a denial under the Edit rule. Evidence: Write calls and their
     results in the subagent transcripts, and `permission_denials`.
  2. Whether Agent was accepted with Agent only in the skill's allowed-tools. Evidence: Agent calls in the main transcript
     and any error or denial in their results.
  3. Save, files read, chunk saves, cost and wall time, as in the main bars.
- **Infrastructure failures:** a run that ends because of a harness cap gets one rerun if the total stays within $30.
  Spend before this run is $23.58.
- **H44d check:** no H44d run ended at the 10-minute background-wait cap. All 26 ended with a result event and a complete
  save. The longest, requests s2, took 1304 s and saved complete.
