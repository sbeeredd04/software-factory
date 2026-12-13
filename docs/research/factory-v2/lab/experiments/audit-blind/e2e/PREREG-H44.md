# H44 pre-registration: the shipped factory:audit skill end to end

Written 2026-12-13 before any run. Nothing is committed.

## Hypothesis

The shipped factory:audit skill (branch exp/dynamic-setup at e05f7a8, worktree `/private/tmp/claude-501/s/920867281542/scratchpad/dyn`, not edited), installed as a
plugin and driven by one headless `claude -p` per kind, reaches the H43 numbers end to end.

## Bars (each judged on its own)

1. Held-out set `audit-blind2` (6 seeded repos): recall >= 0.8 per kind for comments, docs and deadcode, scored by
   `audit-blind2/score.py --raw` (+-2 line rule; deadcode counts findings[] only). The nearest-label look-alike rate is reported.
2. Real repos requests, uvicorn, marshmallow, pino, comments kind:
   a. Reasonless-suppression coverage >= 0.9, pooled, against `audit-real/coverage_v2.py`'s grep denominator (cls
      "suppression"; bare and code-only both count since `audit.code_is_reason` defaults false). Caught = a saved finding
      (any rule, any confidence) in the same file within +-2 lines. TODO-without-ticket coverage is reported, not a bar.
   b. Comments precision >= 0.8 (strict: unclear counts false) on a sample of 40 saved findings, verified as audit-real
      did: my own check, written before the verifier's output is opened, plus a verifier container per repo; final true only
      when both say true.
3. Skill flow: every run's `audit save` accepts the report (a saved `.factory/audit/<kind>.json` exists and no refused
   citations remain). Reported per run: refused saves (count of `audit save` calls that returned an error), candidates kept
   and dropped, and the uncovered file list. Bar: 22/22 runs end with an accepted save.

## Protocol

- FROZEN.txt verified before any run: all 6 label hashes and repo HEADs match, repos clean. Labels are not opened until every
  run is done and the outputs are hashed into `audit-e2e/OUTPUTS.sha256`.
- Runner `audit-e2e/run_e2e.sh`: image localhost/factory-bench:dev, model claude-sonnet-5-5 (subagents forced to it),
  FACTORY_UNATTENDED=1. `git archive HEAD` of the repo into /work, `git init` + commit, trust /work, then the install
  steps of armsetup.py's factory_setup verbatim (copy .claude-plugin and plugins from the dyn worktree to /opt/factory-src,
  factory setup, set-checks, setup, local marketplace source, doctor, plugin marketplace add, install factory and
  factory-design at project scope, commit). Then one `claude -p "Run factory:audit for <kind> and save the report."`,
  --permission-mode dontAsk, --allowedTools Read Glob Grep Edit Write Skill Agent "Bash(factory *)", stream-json transcript,
  max 250 turns, 2400 s timeout. Output: `/work/.factory/audit/<kind>.json`. Project edits are checked with git status.
- Runs: 6 blind repos x 3 kinds = 18, plus 4 real repos x comments = 4. One seed, no retries of a finished run. A run
  that fails for an infrastructure reason (container, auth, install) before the claude call is rerun once and reported.
- Per-run budget: $1.00 blind, $3.00 real, $1.00 verifier. Stop launching new runs at $20 spent; the cap is $25.
  At most 4 containers at once, named audit-e2e-*, run with --rm and removed on exit.
- Blind scoring input: `audit-blind2/raw/e2e/<repo>.<kind>.json` = {"findings": saved findings with confidence != doubt,
  "doubt": saved findings with confidence == doubt}. A run with no saved report scores as empty.
- Comments sample: pooled saved comments findings of the 4 real repos with confidence != doubt; 40 drawn with
  random.Random(43), allocated proportionally per repo (largest remainder); all if 40 or fewer.
- Verifier: `audit-real/prompts/verify.txt` with <<RULES>> = the comments section of the shipped
  `skills/audit/references/read.md` (the rules the skill was given), one container per repo, read-only tools, $1.00 cap.
- Smoke: the first run (blind mdlinkcheck comments) is a normal run under this protocol. If it shows a harness defect that
  is not the skill's (for example the plugin not installing), the fix is written here as an amendment before any other run,
  and the smoke cell is rerun.

## Additions before any run (after review, still label-free)

- The grep denominator is frozen in `audit-e2e/coverage-denominator.json` (coverage_v2.py on all four clones; sha256
  58ab67d2b3237d18d7f65d2ee5eb52a5181d00729933a9207d83a8f39972937a). Suppressions: requests 31, uvicorn 106,
  marshmallow 55, pino 12 (204 pooled). TODOs: 10, 2, 3, 10. uvicorn, marshmallow and pino lists equal coverage-denominator-v2.json.
  `git archive HEAD` holds every tracked file in all four (no export-ignore loss).
- Runner sha256 2a8c814afdfd1726e0edbe2694f44b68639cb95996736e12c361c3740b1f12ff (doctor recorded, not fatal, as in armsetup.py).
- Files that factory setup adds (`runs/<cell>/setup_files.txt`) are in the container's git; findings on them are excluded
  from blind scoring, coverage and the precision sample, and reported separately.
- A run that ends on budget, max turns or timeout is a skill-flow failure (no rerun); its saved report, if any, is still scored.
- Smoke: two runs first, blind mdlinkcheck comments ($1.50) and real requests comments ($4.00). From their measured cost c,
  the remaining per-run caps are min(2.5 x c, $1.50) blind and min(2.5 x c, $4.00) real, written here before launch.
  Reserve $3 for verifiers. If the projection (smoke-measured cost x runs left + $3) exceeds $22, the order is: the 3 other
  real repos, then blind repos alphabetically, all 3 kinds per repo; cells not run are "not evaluated" and their bar has no verdict.
- Launch: one background driver, at most 4 containers.

## Amendments

1. (after smoke 1, before any other run; no label opened) Both smoke runs (mdlinkcheck, requests; $0.10 each, 4 turns)
   ended with no report. The first Bash call was `factory audit collect comments | head -c 6000; ls .../references`;
   dontAsk denied it because only `Bash(factory *)` was allowed, which is also the only shell rule the project's own
   factory setup profile writes. The model then stopped and asked for permission instead of retrying the bare command.
   This is recorded as a skill-flow failure under the profile's own permissions (2/2). For the measured runs, allowedTools
   adds the bench's shared tools (Bash(python3 *), git status/diff/log) plus read-only head, tail, ls, wc, cat and jq.
   Smoke outputs are kept in `runs-smoke1/`; the two smoke cells are rerun. Runner sha256 5cd951c2100f10268bf5c6a62704b8912791f4bf4e9571e51098a1b6db9e0e1a.
2. (after smoke 2, before any other run; no label opened) The rerun was denied the same command again. Two $0.03 probes
   (runs-smoke2/, prompt "run exactly this command") showed the cause: the `ls` of the plugin's own references folder,
   /opt/factory-src/... , is outside the working directory, and dontAsk denies that whatever the Bash rule; with
   `--add-dir /opt/factory-src` the same command ran. Under a normal install the plugin also lives outside the project
   (~/.claude/plugins), so an unattended run of the skill as shipped may hit this (not tested with a ~/.claude/plugins install). Measured runs add `--add-dir /opt/factory-src`
   (read access to the plugin source only). Smoke failures so far: 4/4 runs saved nothing ($0.23 total incl. probes).
   Runner sha256 d5bd435952f5546f62420269e9fb18f6e41fc9001d8505275692beb9915abe1f.
3. (after smoke 3, before any measured run; no label opened) With --add-dir, mdlinkcheck comments saved a report ($0.12),
   but requests comments did not: the model composed compound Bash scripts (for loops with sed, mkdir, a redirect to /tmp,
   a python heredoc that writes the draft and pipes `factory audit save`), dontAsk denied them, and the model stopped
   without saving instead of falling back to Write plus a bare `factory audit save`. That run had also planned to cover
   only 1 file (hooks.py) of the read scope. Two probes replaying the literal denied commands under plain `Bash` in
   allowedTools (as bench run.py --open-bash does) plus --add-dir /opt/factory-src ran with 0 denials ($0.16).
   Decision: two results are kept apart.
   - Flow under the shipped permissions: smoke runs 1-3 (runs-smoke1..3). Under `Bash(factory *)` (the profile factory
     setup writes) 0/2 saved; under the wider read-only list 0/2; with --add-dir 1/2. Bar 3 is judged FAIL for the shipped
     permission profile on this evidence, before any measured run.
   - Quality bars: all 22 cells run under the final config, plain Bash allowed, --add-dir /opt/factory-src, dontAsk. Every
     non-`factory` Bash command per run is listed and writes or project commands are flagged. The smoke-3 mdlinkcheck
     comments run is not reused; that cell is rerun under the final config.
   Budget: the cost-derived caps are dropped (the smoke runs did not do the full read). Per-run caps stay $1.50 blind and
   $4.00 real; stop launching at $20 total spent including smoke and probes (spent so far $0.83). Launch order:
   real uvicorn, marshmallow, pino, requests, then blind repos alphabetically, comments, docs, deadcode each.
   Runner sha256 5682f2ff57c6dd8fad7d2930f8a21379f9312e73bb5ede451877e74eccfb4412.
4. (after the first batch, before any scoring; no label opened) The first batch of 22 ran ($5.83) while the dyn worktree's
   files changed under it: audit_guide.py appeared at 07:19:26, audit.py changed at 07:20:06, and SKILL.md and the references
   changed between 07:20:25 and 07:20:34, all uncommitted. The runner copied the working tree at setup, so 5 cells ran a new
   SKILL.md and others may have run a changed kernel, and earlier edits can't be ruled out. None of the first batch is
   scored; it is kept in `runs-contaminated/`. All 22 cells are rerun from `audit-e2e/factory-e05f7a8`, a
   `git archive e05f7a8 .claude-plugin plugins` of the dyn branch, which the runner now copies. Same caps and order.
   The $20 stop rule counts every dollar spent, including the contaminated batch. Runner sha256 c0027ad912cc0d41779690788c800e7c2506a14ef1aeca8b80b105eaa648145d.
