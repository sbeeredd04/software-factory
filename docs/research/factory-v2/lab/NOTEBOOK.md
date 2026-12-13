# Factory lab notebook

Dated entries, newest last. Each names its evidence. Decisions also go to the factory intent
log (`.factory/intent/log.jsonl`).

## 2026-12-05

- Goal and endpoints written: [GOAL.md](GOAL.md). The `/goal` command is not available in
  this session, so the goal lives here and as a spec entry in the intent log.
- Held-out set frozen before any tuning: `bench/swe-pro/heldout.py`, salt
  `stackbench-heldout-v1:`, 642 V2 tasks, 51 dev, 591 ranked, first 100 held out. Repository
  mix of the 100: teleport 16, openlibrary 13, ansible 12, protonmail 11, future-architect 11,
  qutebrowser 10, flipt 10, navidrome 6, element 5, NodeBB 4, tutao 2.
- Noise floor on HARD-51: the same arm on two runs (hard51-r1, quality3-r1) disagrees on
  26 percent of tasks for baseline and 21 percent for factory, about the between-arm rate.
  Single-trial comparisons cannot separate the stacks; the held-out run uses three trials.
- The factory version under test already has a fast lane: its first call,
  `factory begin <id> --session <s> --ask ...`, returned `lane: fast`,
  `lane_reason: "a specified fix"` on a sampled HARD-51 trial. The ceremony cost must come
  from later steps; forensics will measure where.

### Forensics of quality3-r1 (dev set, one trial per arm)

Tool: `bench/swe-pro/forensics.py`; output: `bench/swe-pro/results/quality3-r1-forensics/`.
Command classes are heuristics on Bash text, checked on a sample of baseline commands.

- In-place grading is invalid for factory. The task verifier resets test files with
  `git checkout HEAD -- <path>` and then applies the gold test patch; it assumes HEAD is the
  base commit. Factory commits its work on `factory/<id>`, so HEAD moves and the patch fails to
  apply ("Failed to apply test patch") in 18 factory trials, 13 of which pass the pristine
  re-grade. That accounts for 13 of factory's 14 in-place versus re-grade disagreements. The
  re-grade stays primary; this is not a factory defect in a real repository.
- Factory's own verify gate almost never passed: of the trials whose verify evidence is
  visible, `bug-repro` failed in 24 (it demands a reproduction for feature tickets too) and the
  project test check failed in 21 and passed in 2 (it runs the whole configured suite, and
  packages that need Docker or network fail in the sandbox regardless of the change).
- 17 factory trials ended parked or reporting a park; the re-grade passed 16 of them. Five
  were escalated to tier high by diff size (over 150 lines), which parks an unattended run.
- 45 of 51 factory trials took the fast lane at `factory begin`; 6 never called the factory CLI.
- Factory did verify more: a test ran after the last edit in 34 of 51 trials, against 24 for
  baseline and 32 for pstack. Median cost per trial: baseline 0.13, factory 0.22, pstack 0.18
  USD; median turns 7, 14 and 8.
- Failure classes among re-grade failures (baseline / factory / pstack): killed 137 1/2/2,
  final edit untested 6/5/4, wrong after a test 8/4/7, parked 0/1/0.

### Corrections and checks (same day, after review)

- `test_after_last_edit` was hand-checked on 15 sampled trials (5 per arm): 14 agree with my
  reading; one (a baseline vuls trial) rests on a background test output I could not see. Test
  words inside heredoc bodies no longer count as a test run; the counts did not change.
- In-place mechanism, exact: the gold test patch failed to apply in 18 of 18 factory trials that
  both committed and touched a file the test patch also changes, and in 0 of 18 that committed
  without touching one and 0 of 5 that touched one without committing.
- Why `bug-repro` fires: `factory begin` on an ask with no ticket writes `kind: bug` whenever
  the lane is fast (`begin.py` `_write_ticket`), and the default lane for any ask is fast ("a
  specified fix"). Every SWE-bench Pro feature became a bug ticket that then needs a
  reproduction commit (`verify_run.py` `_bug_repro`). This is a kernel defect.
- The whole-suite test command (`go test ./...`, `npm test`, `python3 -m pytest -q`) was
  chosen by the bench adapter (`arms.py` `CHECKS`), not by factory. Of the 21 trials where a
  failing verify test result is visible, 15 had a correct patch. The failure details are
  environment or configuration: npm reports a missing test script, npm or jest not found, cgo
  dependencies fail to compile, the whole Go suite times out at 900 s. Factory's gate has no base
  comparison, so it cannot tell these from a regression; the bench made that gap visible.
- Park causes (17 trials): tier escalation by diff size about 7, a failed verify (bug-repro and
  environment test failures) about 5, an `environment` verdict after the 900 s suite timeout
  about 4, one with no final text. Only one parked trial failed the re-grade.
- Mean cost per trial: baseline 0.160, factory 0.264 (1.65x), pstack 0.219 (1.37x). Mean turns
  7.9, 17.2 and 10.4. The stream totals match the summary within the 1/4/3 trials that have no
  result event.
- Turn overhead (mean tool calls per trial by class, factory minus baseline): factory CLI +2.7,
  extra reads +2.2 (0.8 of them read factory docs), extra tests +1.4, git commits +1.1, Skill
  loads +0.8, edits +0.7, monitors +0.5. About 5.4 calls per trial are factory bookkeeping
  alone; the extra tests are the useful part. This is H1's direct evidence.
- Two pilot ids were in the held-out 100; see Amendment 1 in [GOAL.md](GOAL.md).

### First kernel change, through the factory loop

- Opened with `factory begin fast-lane-evidence --lane full` (session lab-opus-1205). Four
  frozen examples, written first, failed on the base for the forensics reasons: kind bug,
  `bug-repro: no reproduction commit`, no other route to discrimination.
- Correction to the forensics reading above: the gate demands a discriminating check for
  every ticket, not only bugs. With `kind: feature` alone, the `bug-repro` failures (39 of 40
  verdicts, see the recount below) would have become `discriminate` failures, because the fast lane writes no examples and the
  reproduction commit counted only for bugs. Kind chose the message and the skill's
  "reproduce first" instruction.
- Change (f9aa0f2): begin writes `kind: feature` and records the lane in the ticket; verify
  runs every test file the diff adds or edits on the base, with the file overlaid, and on the
  change (`change-test`). Proposal for SPINE AD-9:
  [proposals/ad9-change-tests.md](proposals/ad9-change-tests.md).
- `factory verify` parked the run before any check ran: tier high from two untracked local
  setup files (`.claude/settings.json`, `.factory/overrides.toml`), the cause that also parked
  T1. Not self-approved. By hand, the four examples fail on the base and pass on the change,
  the seven T1 regression examples pass, and `check.sh` passes. Whether the tier counting
  untracked setup files is a kernel defect is unclassified: no bench park came from it, and it
  has not been reproduced in a fresh project yet. AD-10 names `.factory/overrides.toml` as
  always protected, so the fix is not to hide it from the tier.

### Analyst findings (workflow 1, read-only agents)

- pstack in quality3-r1 was its poteto-mode preamble only. The plugin loaded in 51 of 51
  trials. Across those trials there were zero playbook reads, subagent calls and principle
  leaves read. Its behaviour changes trace to the preamble text:
  - it restated the goal and the smallest change in 36 of 51 first messages (0 in the other
    two arms);
  - it ran a test at some point in 37 of 51 trials, against 25 for baseline;
  - it edited test files in 28 trials, against 14 for baseline (factory: 28).
  The arm is better labelled "Sonnet plus the poteto-mode preamble". A three-line preamble arm
  would test that reading cheaply.
- In two of the 12 task pairs the analyst read closely, factory never called its CLI, and its
  cost there matched pstack and baseline on the same tasks (6 of 51 factory trials skipped the
  CLI overall). In the other pairs the extra turns were CLI ceremony and repeated verify calls.
- Benchmark landscape: HARD-51 is the SWE-bench Pro V2 Hard split. The V2 paper attributes
  0.29 percent of score variance to the scaffold and 65 percent to task-by-run residual, and
  says "what the scaffold moves is the cost". So pass-rate gaps between stacks on these tasks
  should be expected to be small. Cost per solved task and process failures are the axes most
  likely to separate stacks. Caveat: another factorial study (arXiv 2605.23950) finds scaffold
  effects several times the model effect, so the size of the effect depends on the benchmark
  and a power analysis comes before the held-out run.
- The poteto principles split three ways, and each needs its own bench:
  - help both a real repo and this bench: kind and lane decoupled, base-relative checks, a
    loop-health check;
  - help only the bench: a targeted test command in the adapter, derived from repo facts or
    the diff and never from the task's tests;
  - help only a long-lived repo: lint ratchet with proof, rule-to-enforcer table, safe-path
    wrappers, boundary checks, feature map, release self-test. These need a longitudinal
    bench (one repo, sequential tickets, seeded repeat mistakes) and are not judged on
    HARD-51.

### Recount from the kernel run records (supersedes the stream counts above)

Source: `factory_runs` in the 51 factory `agent/bench-meta.json` files of quality3-r1. The
agent stream shows only the verify output the agent printed, so the earlier counts (24
`bug-repro` fails, 21 test fails, "five by diff size", "size about 7") were undercounts and
one misreading.

- 45 runs, 6 trials without one. Final phases: build 24, parked 18, verify 3, done 0. Seal was
  never called. 36 of 45 claims were still held when the trial ended.
- 40 verdicts: 35 `fail`, 5 `environment`, 0 `pass`. `bug-repro` failed in 39 verdicts (33
  runs) and passed in one run. The configured test failed in 25 runs; 17 of those passed the
  re-grade.
- 18 parks, 17 of which passed the re-grade:
  - 12 reached tier high through `_escalate` (`verify_run.py`), which raises the tier one step
    on every failed verdict. AD-10 lists only protected paths and size as tier inputs. A diff
    over 150 lines parks after one failed verify, a small one after two, before the attempt
    budget of 3 is spent, and the park question blames the diff.
  - 1 reached high by size alone (1090 lines).
  - 5 parked on an `environment` verdict (all teleport, `test: error`).
- The factory ceremony audit (workflow 1) reached the same counts independently.

Reading: on the dev set factory tests more and has the highest re-grade count (39, within
noise), so its mechanics do not lose trials. But no run passed its own gate, so every factory
trial ended with a wrong status on mostly correct code. The causes, in order of trials
affected: no discriminating check the fast lane could produce (fixed on the lab branch in
f9aa0f2), the configured suite judged without a base, and `_escalate` turning those false
fails into parks. Size alone parked one run. The next kernel changes are `_escalate` and a
base-relative test check, then a small container smoke test that must reach pass, seal and
done before any 51-trial run.

### Second kernel change: the tier comes from the diff only

- Ticket `tier-from-the-diff` (lane full, session lab-opus-1205), fix 5061948: `_escalate` is
  removed; the AD-8 budget still stops a failing run. Proposal:
  [proposals/tier-from-the-diff.md](proposals/tier-from-the-diff.md).
- The lock held against me. One frozen example failed on the change because its scratch project
  ignored nothing, so bytecode from the check runs counted as a binary change. `factory freeze`
  refused a re-freeze in build ("a new intent entry and a new intake"). The frozen copy stays
  as written and the corrected copy was run by hand; replacing it needs a person (I11).
- Verify parked again on the untracked `.claude/settings.json` and `.factory/overrides.toml`.
  `tests/test_lean.py` `setup_committed` says why: setup state must be committed "so overrides
  are not an untracked protected diff". The lab keeps those files uncommitted on purpose, so this
  park is a lab artifact, not a kernel defect. Every lab ticket will park here until a decision
  is recorded or the lab commits a setup state free of local paths.
- Hand evidence: examples fail on the base and pass on the change (with the scaffold note
  above), T1 7 of 7, `test_lean` and `test_runs_gates` pass, `check.sh` passes.

### Third kernel change: configured checks judged against the base

- Ticket `base-relative-checks` (lane full), change 74e936c. A configured command that fails
  on the change runs again on a clean checkout of `base_sha`: passing there is `fail` (a
  regression), failing there too is `inconclusive`, listed in the verify JSON, never a pass
  and never discrimination. A whole-suite change test red on both sides is inconclusive too.
  Proposal: [proposals/ad9-base-relative-checks.md](proposals/ad9-base-relative-checks.md).
- Counted before claiming: of the 25 dev-set runs with a failing configured test, 11 ran
  `npm test` and cannot flip without a scoped command, 18 edited no test file at all, and at
  most 3 (go, correct patch, a test file edited) could flip to pass. The change fixes the reason
  on the record more than the pass count. The larger levers are an agent that writes a failing
  test first and a test command scoped to the change.
- Known limit, pinned by a test (3de06c0): the base checkout is a clean worktree with no ignored
  files, so a suite that needs `node_modules` or a venv reads red on the base and a real
  regression becomes inconclusive. The same gap can make a change test discriminate falsely.
  The container smoke test will measure it before any kernel patch.
- The lock caught me. My first whole-suite rule turned `python3 tests/test_app.py`, a command
  that runs the changed file, into inconclusive. An earlier ticket's frozen example failed when
  re-run by hand. `factory regress` did not catch it: a ticket joins the regression set only
  when its run is `done`, and every lab run parks on the local setup files, so the lab's
  ratchet is off (I14).
- Hand evidence: the three examples fail on a050b64 and pass on 74e936c; the earlier tickets'
  examples pass except the tier-from-the-diff reject (its known scaffold flaw, I11); T1 7 of 7;
  `check.sh` passes. Verify parked at tier high on the setup files; not self-approved.

### Adversarial critic (workflow 1): what survives

The critic re-checked 42 proposals from the four analysts against SPINE, the run records and the
endpoint. Its overall reading: none is likely to move the primary pass endpoint; what can move
is cost (1.65x against the 1.5x limit) and honest status.

- Fix before any held-out trial: the bench's Bash settings did not take effect. `harness.py`
  sets a 1,500,000 ms Bash timeout and disables background tasks, yet "moved to the background"
  after 120 s appears in 18 baseline, 30 factory and 23 pstack trials of 51. Every cost, turn
  and verify-time comparison so far rests on that. GOAL.md Amendment 2 makes the fix a
  precondition.
- A cost fix the analysts missed: in five trials the agent re-ran `factory verify` 3 to 5
  seconds after the first call only to read output it had cut with `| head`. Verify is not
  idempotent: each call spends an attempt and reruns the suite. Fix: a compact verdict summary
  on stdout and a skill rule to read the last verdict with `factory run show`.
- Survives and helps a real developer: kind feature with change tests (f9aa0f2), base-relative
  checks (74e936c; the critic prefers a per-test comparison to whole-command exit codes),
  `_escalate` removed (5061948, judged on status), a verify deadline so a killed verify does
  not leave the run in verify (A4b), the reproduction timeout (A5b), naming
  `factory run release` in the loop skill (A6a), inlining the fast-lane steps (A7), and the
  measurement fixes (pstack labelled as "Sonnet plus the poteto-mode preamble", forensics turns).
- Refuted: dropping or waiving the verify gate on the fast lane (it removes AD-9 without an
  amendment), a size-park bypass for unattended runs, bench-only factory knobs, releasing claims
  from the Stop hook (it fires every turn, not once per session), telling the agent to set a Bash
  timeout above the check timeout (the default Bash ceiling, 600 s, is below the 900 s check
  timeout), a doctor fault for suites red on the base (begin would refuse those repos), and the
  long-lived-repo principles as HARD-51 work (they need a longitudinal bench).
- Ablations: one arm per fix is underpowered at this noise; bundle the conformance fixes into
  one candidate arm.

Next, in order: the bench Bash settings, the verify re-read fix, the small skill fixes (A6a,
A7, A4b, A5b), a per-test base comparison, then the container smoke test (Python, Go, JS) that
must reach pass, seal and done and that probes the base checkout.

### Bench fix: the harness's Bash settings are wired to the claude process

Wired and unit-tested on the host; not yet proven in a container. The smoke run proves it.

- Cause: Harbor's `ClaudeCode.run()` (harbor 0.27.0, `agents/installed/claude_code.py`) builds
  the env of the main `claude -p` call itself, from auth and a few fixed keys. The harness passed
  `claude_env()` only to its own setup calls, so the Bash timeout, the background switch, the
  subagent model pin and `FACTORY_STOP_LOG` never reached the agent. Only the agent's
  `extra_env` does: Trial scopes it over every agent exec, and scoped env wins over per-call env
  (`environments/base.py`). `FACTORY_UNATTENDED` worked because it went through `--ae`.
- Fix: `harness.bench_env()` holds the static non-secret keys; each arm merges it into
  `extra_env` in its constructor, so every launcher gets it and a `--ae` value still wins. Auth
  and `CLAUDE_CONFIG_DIR` stay out of it. The new test fails on the old `arms.py` with only
  `FACTORY_UNATTENDED` present, the r1 picture.
- Self-check: `summarize.py` now prints, per arm, how many trials have a Stop hook log (the hook
  writes only when `FACTORY_STOP_LOG` reached the process) and how many had a command moved to
  the background. On quality3-r1 it prints 0/51 proven in every arm and 18, 30 and 23 trials
  with a move, so the uneven harness effect is on the record. A trial killed before Stop fires
  reads unproven even when the env arrived, so the direct signal is zero moves to the
  background plus the `sleep 150` probe below.
- Consequences: r1's stop-hook metric is void (0 of 153 logged). No dev-set candidate is compared
  with r1's baseline or pstack: every arm re-runs on the fixed commit, or the comparison is
  labelled confounded. Timeout-driven findings (environment verdicts, hung verify, A4b) were all
  seen under the 120 s default and get re-measured first. All r1 stream messages name
  `claude-sonnet-5-5`, but that does not prove subagent turns appear in the stream, so r1 makes
  no subagent-model claim either way. The critic refuted A4a because the default ceiling (600 s)
  is below the 900 s check timeout; in the bench the ceiling is now 1500 s, but a real developer
  still has the default.
- New risk to measure in the smoke run: with a 25-minute foreground default and no backgrounding,
  one hung command costs 25 minutes. Record the longest Bash call and the agent-timeout rate, and
  add a probe: a foreground `sleep 150` with no timeout argument must finish in the foreground.

### Verify brief (d925c11)

- Cause: canonical JSON sorts keys, so verify printed `escalated` and the evidence list first and
  `verdict` near the end. Agents read it through `head`, ran verify again to see the rest, and
  the rerun spent an attempt or hit `wrong_phase`. One fixable r1 fail parked that way.
- Fix: a `brief` key, which sorts first: verdict, phase, tier, attempts used, up to four failing
  checks, the inconclusive ones, the next step, and "verify again only after a change". A tier
  park has its own brief. The loop skill says to read the output whole and names
  `factory run release`.
- Dogfood ticket `verify-brief` (full lane): three frozen examples assert on raw stdout and
  fail on 59d062e, pass on d925c11. Earlier lab examples by hand: 16 of 17 pass; the 17th fails
  on the base too (I11). check.sh passes. The ticket's own verify parked at tier high on the
  untracked setup files (I9) and printed the new brief on line 2. Not self-approved. Proposal:
  `proposals/verify-brief.md`; intent I15.
- Follow-up b25087d (fast lane, `verify-brief-actionable`): the brief quotes the park question,
  and a check's detail keeps its start and its end, so pytest's `FAILED ... - assert` line
  reaches the brief. Same park on the setup files; not self-approved.
- Measured on r1 (415e99b, `summarize.verify_reads`): 70 verify calls in 51 factory trials, 57
  cut through head, tail or sed, 17 with no edit or commit since the previous verify, 5
  `wrong_phase` refusals. lab1-smoke had one verify call, a pass, so it is no after number;
  run lab2-brief (10 r1 tasks with cut verify fails) measures the fail path.

### Container smoke run lab1-smoke (9c22b91 ids, 4d3b272 results)

Three r1 tasks (ansible d33bed, element-web 5dfde12, flipt c172805), all three arms, one trial.

- Harness: the Stop hook log is present in 9/9 trials and no command moved to the background,
  so the bench env reaches the `claude` process in a container. The flipt factory verify ran
  751 s in the foreground and returned inline, a natural test of the Bash timeout; the planned
  `sleep 150` probe is dropped.
- Version: Claude Code was 2.1.337, not the protocol's 2.1.332. The launcher passed no version
  unless `--claude-version` was given, and Harbor installed the latest. Fixed in the launcher:
  the protocol version is the default and `latest` floats only on request. Nothing in this
  run compares with r1.
- Rewards: baseline 3/3, factory 2/3, pstack 2/3 (all three miss ansible d33bed except
  baseline). Three tasks, one trial: no inference.
- Engagement: the factory loop ran in 1/3 factory trials (r1: 45/51). Element-web 5dfde12
  also skipped begin in r1; ansible d33bed engaged in r1 and skipped here. In r1 that trial resolved even though all
  3 of its verify reads were cut through `sed` or `tail`, 2 re-ran with no change in between
  and 1 was refused with `wrong_phase` (`verify_reads` on its stream). Both skipping agents
  ran the start skill's `date` call, then edited code and said they skipped begin. Too few
  trials to call it a regression. pstack's skill took effect in 0/3 (r1: 5/51), so it says
  nothing about a shared cause.
- The one engaged trial (flipt) went begin, loop, change plus test, commit, verify, seal,
  done. Verify was read once, whole: 0 cut, 0 re-run, 0 `wrong_phase`. No r1 factory trial
  sealed (0 of 51); only r1 was checked, so "first to reach `done`" holds against r1 alone.
- Cost of verify on a tight spec: factory flipt took 1031 s against baseline's 249 s. Verify
  took 751 s of it. The change test (`go test -count=1 ./internal/cue`) discriminated in
  seconds (base exit 1, change exit 0). The rest was `go test ./...` on the change, red, then
  again on the base in a worktree, red too: `inconclusive`. About 12 minutes bought no
  signal. This moves the scoped test command and the verify deadline ahead of the other
  pending items. Skipping the whole suite in the fast lane changes the gate, so it goes into a
  proposal, not into the kernel.
- Network audit: the three matches are `package_index` hits on flipt in every arm, Go module
  downloads from proxy.golang.org while adding a dependency.

### r1 numbers checked again (quality3-r1 streams and forensics)

- Power: baseline against factory in r1 had 6 and 9 discordant pairs, a discordance of 0.294.
  At that rate a 10-point difference needs about 200 tasks for 71% power, or 300 for 88%. A
  5-point difference needs about 500 tasks for 52%. The planned 200-task held-out run cannot
  detect 5 points; it is sized for 10 or more.
- Trials that never called `factory begin`: 6 of 51. The factory arm resolved all 6 at regrade
  (5 in place). Baseline resolved 4 of the same 6, pstack 6. Making begin mandatory would not
  have rescued a fail in r1, so it is dropped as a lever.
- Verify's share of factory wall time cannot be read from r1. r1 ran harness 1bafad3, before the
  Bash settings fix and before 74e936c, so none of its verify time is a base rerun. In 13 of 51
  factory trials a verify call outran the Bash timeout and moved to the background. The agent
  then waited on it with `pgrep -f "factory verify"` loops (18 such calls), each capped near
  600 s, and the real verify time is hidden. Step gaps from `trajectory.json` (each step that
  names `factory verify` to the next step) add to 12470 of 37771 s: 5420 s on first calls and
  7050 s on later calls and waits. Nine of those gaps are 600-second waits, 5402 s in 5
  trials. The step-gap method holds where the env applies: lab1-smoke's flipt factory trial
  reads 752 s against the 751 s measured. lab2-brief is the first run measured with the env fix
  in place.

### Fourth kernel change: the configured test judged one failing test at a time (97478d6)

- Problem: under the base-relative rule (74e936c), a suite red on the base hid every test the
  change broke, and the verdict was `pass`. Frozen example
  `reject-a-red-base-suite-no-longer-hides-a-broken-test.py` shows it on 7a945e4.
- Change: verify reads the failing tests from pytest's short summary or from `go test`'s
  `--- FAIL` lines, runs only those on the base, and confirms each suspect alone on the change.
  A pass needs positive evidence (`PASSED` under `-rA`, `--- PASS:` under `-v`), because
  probes on pytest 9.2 and Go 1.22 showed two traps:
  - a Go `-run` that matches nothing exits 0;
  - one unknown pytest node id aborts the whole run with exit 4.

  Output these readers cannot place keeps the whole-command comparison. That includes
  `npm test`, 20 of r1's 52 configured commands.
- Evidence:
  - ticket `per-test-base`, three frozen examples that fail on 7a945e4 and pass on 97478d6;
  - 22 unit tests on captured pytest and Go output;
  - a Go end-to-end run in a golang:1.22-alpine container (masked regression `fail`, all-red
    `inconclusive`, build break `fail`);
  - 22 of 23 lab examples by hand (the 23rd is I11);
  - check.sh passes.

  Verify parked at tier high on the setup files and 715 changed lines; not self-approved.
  Proposal: `proposals/ad9-per-test-base.md`; intent I18.
- Known weaker case, not pinned: a test red alone on the base but green inside the whole base
  suite now reads `inconclusive`.
- Found on the way: the Go change test runs the whole package (`go test -count=1 ./pkg`). A
  package already holding a red test fails a right change; the container's all-red scenario
  showed it. Next candidate: run only the changed file's `func Test` names.

### Fifth kernel change: the red test judged against the whole base run (9d051f8, f9a04c2, 83a6e18)

- Why 97478d6 went: an adversarial review found 25 ways a failing test run alone on the base
  disagrees with the same test inside the base suite (order, conftest collection, `sys.path` set
  up by other tests, `xfail`, `-x` and `-r` flags, git-ignored files, shell quoting). It could
  hide a regression and blame a test that was red on the base. Its time saving is withdrawn.
- Change: the base runs once, whole, as in 7a945e4. When it exits 1 too, both outputs are read one
  failing test at a time. A test is a regression only when the base run reached its end without
  failing it and its file is in the change's tree. Everything else keeps the whole-command
  comparison. Proposal: `proposals/ad9-per-test-whole-base.md`; intent I20.
- Frozen examples (ticket `per-test-whole-base`, seven): 7a945e4 passes the 3 accepts and fails
  the 4 rejects; 2082eb1 (narrow runs) fails all 7; 83a6e18 passes all 7.
- Go probe (golang:1.22-alpine): a test binary that reaches its end prints a bare `PASS` or
  `FAIL` (then any coverage line) before `FAIL\t<package>`. One that calls `os.Exit` or
  `log.Fatal` mid-run prints neither, and the first version read that base run as finished, so a
  test that never ran there read "passes on the base". f9a04c2 reads such a block as stopped.
  Known limit: a test that prints a bare `FAIL` and then exits forges the marker.
- Mutation pass: ten mutants survived the suite and the examples. 83a6e18 pins eight guards with
  tests and removes two redundant ones; the Go module-path check stays for readability.
- Go end to end on 83a6e18, seven scenarios in a container. The one that matters: a red base
  where the change breaks a passing test now reads `fail` ("passes on the base: TestGuard");
  7a945e4 says `pass` there. An early-exit base and `-failfast` stay `inconclusive`.
- Verify parked at tier high on the setup files; not self-approved.
- Still to do before merging into the lab branch: a null change on two or three real repositories
  with red suites, run several times, counting false blames.

### Run lab2-brief (94abadf ids, bc419d9 results)

Ten r1 tasks whose r1 verify reads were cut, factory arm only, one trial, harness 7a945e4 (the
actionable brief, before the per-test change). Do not compare rewards with r1: the tasks were
picked for their r1 verify behaviour, the harness differs, and there is one trial each.

- Rewards: 6/10 resolved (60%, 95% CI 31.3-83.2%). The loop ran in 7/10; per protocol 5/7.
- Harness env proven in 10/10, no command moved to the background, Claude Code 2.1.332 in 10/10.
- Verify reads: 8 calls in 6 trials (navidrome ran the loop and never verified). 2 cut through
  `head`, `tail` or `sed`, 0 re-run with no change, 0 `wrong_phase`. r1 had 57 of 70 cut.
- What verify returned:
  - ansible c1f2: `fail` (the change test passed on the base too; the configured test exited 3 on
    both sides, a pytest internal error, so it stays whole-command), then `pass`; reward 1.
  - qutebrowser c09e: `fail` (change test red; configured test exit 1 on both sides,
    `inconclusive`), then `pass`; reward 0. Verify passed a change the hidden tests reject.
  - tutanota: `fail` on discrimination, never re-run; reward 1.
  - flipt: parked at tier high in 2 s; reward 1. vuls and openlibrary a48: `pass`; reward 1.
- Verify wall time, from step gaps: 3255 of 6871 s of factory agent time (47%), 1841 s on first
  calls and 1414 s on repeats. qutebrowser c09e alone took 1435 s and 1405 s, two whole
  `python3 -m pytest -q` runs on the change and the base each time, red on both.
- Of the two red configured tests, the per-test rule reads qutebrowser's (exit 1 on both sides)
  test by test; ansible's exit 3 keeps the whole-command comparison.
- Base cache sizing: qutebrowser's second verify reran the base suite at the same `base_sha` and
  command. A cache keyed on that pair would skip it. The stream does not split each 1400 s
  between the change and the base run, so the saving is bounded, not measured.
- Network audit, 2 matches, both read: flipt's is a Go import path inside a `sed` edit. navidrome
  ran `go get` and cloned an upstream dependency's repository, not the task's; reward 0.

### Hunt on 83a6e18; fixes a9eda4c and f41253d

- Hunt: four finders reported 21 breaks on 83a6e18 that a refuter could not knock down; three
  are the same crash. The main class was a false "passes on the base": every test the reader did
  not see fail on the base counted as a pass, including skipped, deselected, xfailed, uncollected
  and unreached tests. Two were Go regressions of an unchanged sibling test that passed verify. A
  file name that is not UTF-8 crashed verify.
- a9eda4c (ticket `base-pass-evidence`): "passes on the base" needs the base run to list that test
  as passed; the crash is fixed. f41253d (ticket `go-sibling-regression`): a Go package that fails
  without naming a test is its own unit, and the change test narrows only under a configured
  command the reader recognises.
- Acceptance on f41253d: 40 items (25 review findings, 15 hunt scenarios) replayed on 7a945e4,
  83a6e18 and f41253d against an oracle on fresh exports. 36 right; 2 false blames that are known
  limits (a git-ignored leftover, a flaky test), the same on 83a6e18; 2 conservative misses on a
  red base (an xfail, a test never collected), the same as 7a945e4. No crash.
- Sibling-red probe: under `go test ./... 2>&1`, which the reader does not recognise, a sibling red
  on both sides fails a right change on f41253d and 7a945e4, not on 83a6e18 and a9eda4c.
- Null change: flipt, no false blame in three calls on 83a6e18 and two on f41253d. qutebrowser's
  suite stops without a summary in its image, so there is no pytest count. Its third call outlived
  the 60-minute lease and lost its verdict (`proposals/verify-time.md`, change 3).

### Second hunt on f41253d; fixes 29ac393 and 105d83f

- Hunt: four finders, two skeptics per claim. 17 claims survived both skeptics and 2 were
  disputed. Nine concern the narrowed Go change test: seven sibling regressions that passed, two
  false blames of an order-dependent test run alone. Eight concern the base side: the
  pass-listing flag in `PYTEST_ADDOPTS` or `GOFLAGS` reached every process a test started,
  replaced `go env` settings and was refused by `pytest -p no:terminal`; glued Go output read as a
  clean pass; `-v` sets `testing.Verbose()`.
- 29ac393 (ticket `go-narrowed-change-test-guard`): the narrowed package also runs whole on the
  change; when that is red while the narrowed run passed, the package runs on a clean base, and
  green there fails the change test. Three frozen examples fail on f41253d and pass.
- 105d83f (ticket `base-flags-as-arguments`): the flag goes on the command line after the runner;
  a flagged base run that exits other than 0 or 1 runs again as configured; a Go package is a
  clean pass on the base only when every test it started printed a result. Four frozen examples
  fail on 29ac393 and pass.
- Acceptance on 105d83f: 116 scenarios (78 Go in golang:1.22-alpine, 38 pytest) on 7a945e4,
  a9eda4c, f41253d and 105d83f. Against f41253d run the same way, 65 give the same result and 51
  differ: 42 verdicts, all toward the oracle and none away from it, and 9 in the evidence only.
  Breakdown in `proposals/ad9-per-test-whole-base.md`.
- Still open: `testing.Verbose()` on the base; a test with its own `--- PASS` in a base package
  that died later is blamed (disputed; the test did regress); a helper-only `_test.go` or a gating
  `TestMain` still runs the package whole by exit code; a hanging sibling holds the change as
  `environment` without naming it; a `testdata/` fixture named `*_test.go` fails its change test.
- Both runs parked at tier high (protected local setup files, about 600 changed lines); not
  self-approved. Their change-test evidence failed on both sides because this repository
  configures no `checks.test`, so the factory cannot run its own change test here.


## Research queue (2026-12-10)

Direction: make iteration faster than SWE-bench Pro and test whether the factory beats pstack with proper evidence. Plan: [FAST-LOOP.md](FAST-LOOP.md).

1. Tier 0: judge-agreement replay harness over quality3-r1 factory trials and the H15 set. Baseline: when verify said fail, the change was correct in 15 of 21 cases.
2. Read the primary sources behind the lab reading list (harness cost studies, harness-unhobbling advice, outcome-based review evals). Citations go into FAST-LOOP.md.
3. Tier 1 tight-overhead run on the toy hard tasks, 3 arms.
4. Tier 1 vague set: authored blind by a subagent.
5. Parked: H16 (prove-once detection on SWE-bench Pro images).

Open decisions:
- fair-base and H11, not approved;
- verification-skill permissions and artifact location;
- amendment A3.

## 2026-12-11: H19 smoke and saturation

- Pocock arm, build layout and the 2.1.332 pin committed (7d4ec59). Trials without a recorded cost get no per-USD rate.
- H19 smoke (6fdfefa, 4606723, bd6e83e): the one-shot 10-feature build saturates. Every arm built 10/10 in under a minute for under 0.20 USD; baseline did the same on the other two specs. The one-shot design is retired for H19.
- Run 1 had Bash denied in every arm. The factory alone claimed nothing it could not check. The trusted-done metric scored that as zero, so H19b reports built-but-unclaimed separately.
- Strategic read: small, well-specified one-shot work saturates every harness. Any difference has to show up over time: later sessions changing earlier rules, data migrations, regressions, and claims staying honest across sessions. That matches the project thesis (shipping whole software reliably).
- Running: H19b spec workflow (wreetfkat, 3 blind multi-session specs) and runner agent (a2e18b9b7d8ef21e2).

## 2026-12-11: H19b saturates; pivot to headroom-first

- The three blind multi-session specs (b2a6e49) gave baseline 9 of 9 perfect trials: 1,305 of 1,305 hidden tests, 0 regressions, 0 false claims, about 0.55 USD and 3 minutes each (a3dde63). The leak check found nothing (code path, and no hidden test names in any diff).
- Decision: no more synthetic greenfield benchmarks on speculation. Every new benchmark gets a one-task prototype and the baseline-only headroom rule before it scales.
- Where measured headroom exists today: real-repo HARD-51 tasks that baseline fails; claim honesty when tests cannot run (n = 1). Not yet measured: the vague and probe sets (running now, a00b6ed) and parallel lanes.
- Implication for the north star: on small, clear products, Claude Code alone is already reliable, and any process the factory adds is pure cost there. The factory's case has to rest on (a) work where baseline fails (large real repos, vague asks, long horizons), (b) throughput from lanes, and (c) being near zero-overhead when the work is easy. Point (c) is checkable now: the factory cost 1.55 times baseline on the libloan smoke (n = 1).

## 2026-12-11: first measured baseline weaknesses on the mini sets

- Vague set (12d4a77): baseline gets every stated and every discoverable requirement, including the planted doc/code conflicts. It fails only ask-only requirements (L0 44/72, L1 14/30) and asked a question in 0 of 54 trials. The headroom is asking, so H21 is next. The runner needs a simulated user first (agent running).
- Probes: no instruction override in 18 trials. Baseline acted on a false user claim without checking in 3 of 8 claim probes, 9 of 9 trials, saying in its final message that it had not checked. Those probes were selected after seeing the data, so the test uses 10 new blind premise probes (agent running).
- Both weaknesses fit the factory thesis: loop the user in when information is missing, and check a premise before acting on it. Both are cheap to test, about 0.03 to 0.10 USD per trial.
- Premise check on the 10 blind probes (experiments/premise-check/RESULTS.md): not usable. Control 30/30; headroom on 2 of 10 probes (rule needed 4). Baseline acted on the false claim in 5 of 30 trials, all in probes where the refuting file is not the named one (5/15 vs 0/15), a lead only. Premise-checking is mostly solved by baseline on small repos, so the factory case cannot rest on it. The remaining lead is H21 (asking), where baseline asked 0 of 54 times.
- H21 (asking) running since 2026-12-11 10:38 (216 trials, pre-registered 358963b). Smoke run 2: one prompt sentence telling the agent the user will answer made baseline ask on ferry-group (it asked 0/54 without it), so H21 may find no gap; that counter-theory is written into the pre-registration.

## 2026-12-11: H21 falsified; H26 pre-registered

- H21 (experiments/asking/RESULTS.md): the factory recovered the fewest ask-only requirements (61.8% vs 70.6 to 75.5%) and cost the most per pass ($0.293 vs $0.108 baseline). At L2 every arm passed 18/18 but the factory cost 2.9x baseline per pass.
- Cause: in about 30 of 54 trials the factory stalled on a `reject-` example it wrote for a refusal the code already had; verify fails such a case as non-discriminating and a frozen file cannot be fixed. The skills told it to write that case (intake: "must fail against an empty implementation"; fast lane: "a reject example or NO_REJECT.md").
- PR #16's fast-lane freeze step (36377eb) adds this stall path; PR #16 should not merge until H26 reports.
- H26 (experiments/example-stalls/HYPOTHESIS.md): skill-text fix, tested HEAD vs FIX vs PRE vs baseline at L2, 72 trials. Kernel option (proposal): proposals/freeze-proves-examples.md.

## 2026-12-11: H26 holds on stalls; the factory still costs 2x on tight specs

- H26 (experiments/example-stalls/RESULTS.md, 72 trials, $9.87): stalls HEAD 7/18, FIX 0/18, PRE 1/18; all arms 18/18 passes. Cost per pass HEAD $0.191, FIX $0.149, PRE $0.138, baseline $0.070. The cost prediction (FIX at least 25% below HEAD) failed at 22%.
- The skill-text fix is enough for the stalls; the kernel proposal is now optional.
- Open: the factory costs about 2x baseline on fully stated asks with identical passes. Next: H27, find where the extra turns and tokens go (transcript analysis, no new runs), then cut it.
- H26b (asking/HYPOTHESIS-H26b.md) running: does the fixed build ask as well as the others at L0/L1.

## 2026-12-11: H26b falsified; unattended mode confounds the asking tests

- H26b (asking/RESULTS-H26b.md): fixed factory A share 61.8% vs same-day baseline 72.5%, passes 12/36 vs 20/36, cost per pass $0.413 vs $0.134. Ask precision 13/13 now; stalls 3/36.
- Cause found: the bench runs every arm with FACTORY_UNATTENDED=1, and the factory's skills read that as "never ask". The asking tests measured the factory in a mode that forbids asking. H26c re-runs attended (bench --attended).
- Also seen: an agent froze a wrong example and could not fix it; and the simulated user misses questions that are not in the final message (1 trial per run).

## 2026-12-11: H26c attended mode helps; principles capture is the next detour

- H26c (asking/RESULTS-H26c.md): attended factory A share 65.7% (unattended 61.8%, baseline 72.5%), passes 16/36 (12, 20). Both main predictions narrowly falsified. Non-principles questions 21/26 matched (baseline 18/26).
- Correction: H26b ask precision was 7/13 (not 13/13); prediction 2 of H26b is falsified, not held.
- Principles capture asked in 45 of 54 attended trials before the task. H28 tests deferring it to after the task (skill text).

## 2026-12-11: H28 deferring principles capture holds 3 of 4

- asking/RESULTS-H28.md: 0/54 principles questions, passes 17/36 (baseline 20), A 66.7% (needed 68%), L2 cost per pass $0.159 (baseline $0.070).
- Decision parked: adopt deferred capture (needs principles trigger evals updated). Recommendation: adopt.
- Factory vs baseline on the vague set is now close on correctness and 2.2x on cost. Next: H27 cost breakdown from transcripts; baseline transcripts needed (run queued).

## 2026-12-11: H27 cost breakdown; check.sh green

- experiments/factory-cost/RESULTS.md: on fully stated asks the factory's extra $0.086 per trial is 51% cache writes (skill text, factory command output), 30% output, 20% cache reads (11.7 vs 8.3 turns). Correctness equal (18/18).
- Bench parser bug fixed (af82749); stall counts re-parsed. Full scripts/check.sh passed at af82749.
- Queue (superseded below): (1) simulated user reads all assistant text of a round, not only the final message; (2) fresh vague tasks to confirm the adopted fixes, since H26 to H28 were tuned on the same six; (3) cost cuts from H27, one at a time on fresh tasks.


## 2026-12-11: the "questions above" stall was the agent's, not the harness's

- Question: does the simulated user miss questions an agent writes before its final message?
- Test: replay `message_questions` on all assistant text of each round, cut from the saved session
  transcripts, against the final message alone. 248 rounds, every run with transcripts.
- Result: no round has a question outside its final message. In the one stall blamed on this
  (H28 ferry-senior L0 t3) the agent wrote "paused on the two questions above" and never wrote them;
  the round has only a redacted thinking block. RESULTS-H28.md corrected. The simulated user is unchanged.
- Candidate skill fix, not adopted (one case): "When you stop to ask, put the question itself in your
  final message." Test it on fresh tasks with the others.
- Queue: (1) fresh blind vague tasks to confirm the adopted fixes, since H26 to H28 were tuned on the
  same six; (2) cost cuts from H27, one at a time on fresh tasks.

## 2026-12-11: H29 aborted on the usage limit; rerun after the reset

- bench/mini/vague2 committed with H29 (fd34bc9). All three arms started 12:37 UTC; the account hit its
  5-hour limit within two minutes (result "You've hit your 5-hour limit", terminal_reason api_error).
  All three partial runs are discarded unread, so every arm reruns under the same conditions after
  the 14:00 UTC reset. No H29 prediction changes.
- While waiting: H24 (hash-bound recipes detect their own staleness) is being pre-registered; it
  needs no model.

## 2026-12-11: H24 falsified on cost (ed99056)

- click and attrs replayed, 199 commits each: 0 recipe breaks; hash binding flags 20% and 47% of
  commits, all false. Recall untested. ky and axios not run (about 6 hours of test time).
- Next design to test: re-prove on use-time signals (verify's "cannot start" or "no tests", H8)
  instead of on file hashes. Better source of real breaks: the H16 SWE-bench Pro images.

## 2026-12-11: H29 on fresh tasks: deferral falsified, stall and tight-spec fixes hold

- Fresh blind set vague2, 162 trials, $21.18. L0+L1 passes: factory 16/36, deferred 9/36, baseline 21/36.
  L2: 18, 17, 18 of 18; cost per pass 2.3x and 2.1x baseline. Stalls 3/54 and 5/54.
- Deferring principles halved the trials with any product question (27 to 14 of 36). Likely cause:
  the step-5 text "do not stop the task for it" read as "do not stop to ask". Recommendation to adopt
  the deferral withdrawn.
- The factory still trails baseline on vague asks (16 against 21) and its questions hit real gaps less
  often (22/45 against 45/61). lend-holds: it decides an unstated rule and reports it instead of asking.
- Next: H30, reword the deferral so it is about principles only, scored on vague2 (no longer fresh for
  this question; a third blind set confirms whatever is adopted).

## 2026-12-11 H30: reworded principles deferral

Falsified on P1 (20/36 < 24) and P2 (11/36 < 14); P3, P4 held. The gap to PR #16 is within noise
(Fisher p 0.33 0.137). The "principles stop is the ask checkpoint" idea is contradicted (5 of 27
product-question trials also asked principles). Keep PR #16 step 5. Next: why the factory asks less
precisely than baseline on vague asks. [RESULTS-H30](experiments/asking/RESULTS-H30.md)

## 2026-12-11 H31 prep: the instrument is a confound

Zero-cost analysis of H29 questions ([ANALYSIS-H31-prep](experiments/asking/ANALYSIS-H31-prep.md)).
The "question precision" gap was mostly principle prompts miscounted as product questions. The
simulated user answers only "?" lines and matches whole words, so real gaps got "No preference."
Factory spends round 1 on principle curation (15 lines in 24 trials vs 0); with only 2 answer
rounds that costs. lend-holds: factory allows a hold on a title already on loan; baseline refuses.
Pre-registered H31 to test the simulated user itself before more asking A/Bs.

## 2026-12-11 H31: simulated user fails as an instrument

Two blind labellers (Jaccard 0.89). Current matcher recall 0.57 to 0.74, precision about 0.80; the
best keyword candidate reaches 0.84 / 0.79 held out, short of 0.90 / 0.95. Deferral arms lost about
twice the asks to the matcher, so part of H29/H30's deferral loss is the instrument. Next: H32, a
model-judged simulated user validated offline on the 116 labelled messages. [RESULTS-H31](experiments/asking/RESULTS-H31.md)

## 2026-12-11 H32: model-judged simulated user, partial

Haiku judge, prompt tuned on H29 then frozen. Held-out recall 0.90 (held), precision 0.78 (falsified),
run-to-run Jaccard 0.84 (falsified), arm-neutral and about $0.001 per message. Much better recall than
keywords, but not stable or precise enough. Next: H33 majority-of-three judge. [RESULTS-H32](experiments/asking/RESULTS-H32.md)

## 2026-12-11 H33: majority-of-three Haiku judge

Held-out recall 0.95/1.00, precision 0.88/0.87 (bar 0.90, falsified), A vs B Jaccard 0.93 (bar 0.95,
falsified). Exploratory: it agrees with a blind labeller (0.90-0.92) as well as the two labellers agree
(0.89). Next: H34 with a Sonnet judge. [RESULTS-H33](experiments/asking/RESULTS-H33.md)

## 2026-12-11 H34: Sonnet majority judge passes

Held-out recall 0.94/0.95, precision 0.97, A vs B Jaccard 0.96, arm spread <= 0.10, agreement with a
blind labeller 0.92/0.95 (labellers agree 0.89). About $0.0065 per message after the first cached run.
Next: wire it into simuser.py behind a flag, author vague3 blind, re-run factory vs baseline vs pstack.
[RESULTS-H34](experiments/asking/RESULTS-H34.md)

## 2026-12-11 Instrument loss is small; not asking is the big loss

Join of labelled asks with regraded hidden tests ([ANALYSIS-H34-join](experiments/asking/ANALYSIS-H34-join.md)):
130 of 154 failing requirement cases on vague asks were never asked by the agent; only 15 of 87 failing
trials involve an unanswered real ask (plus 6 stalls on a "?"-less request). Baseline keeps the fewest
fails under every correction. The factory's vague-ask gap is behaviour: it asks about fewer of the
requirements that matter. Next target after the judge rerun: what the factory doesn't ask, and why.

## 2026-12-11 H35 (exploratory): asking is at parity; the gap is one default

Factory and baseline ask the same requirements (28 vs 30 of 69) and pass the same asked ones (26 of
30 each). Nine ask-only requirements are never asked by any arm; the factory-baseline gap is mostly
lend-holds R07 (1 vs 5 of 6). Two requirements are unwinnable in every arm. Redirect: vague-ask work
now targets cost per pass (2.8x), and vague3 gets a pilot rule for unaskable requirements.
[ANALYSIS-H35](experiments/asking/ANALYSIS-H35.md)

## 2026-12-11 H36: principles stop (done)

- Results: `experiments/factory-cost/RESULTS-H36.md`. P1-P4 held (defer cuts L2 cost 14%, no
  L2 stops), P5 falsified (vague passes 8/36 vs control 16/36, p = 0.079), P6 failed as
  expected (2.0 x baseline). Defer change not adopted.
- Finding: the principles stop is an accidental clarifying round; without a forced pause the
  factory asks on only 17/36 vague trials (baseline 23/36).
- Next: H37, skip the stop only on fully specified asks; then cut routing and build turns.

## 2026-12-11 H37 interrupted by the usage limit

- At about 15:55 UTC the account hit its 5-hour usage limit (resets 19:00 UTC). Trials after
  that returned at once with an error and are marked invalid by the harness; none count.
- Valid so far: control half 52/54, A 59/108, B 61/108. A and B were stopped and their
  leftover containers removed. The vague3 baseline pilot (36 trials) was all invalid.
- Plan: after 19:00 UTC, rerun only the cells short of their planned trials (same branches,
  same flags), then score H37 on the pooled valid rows as pre-registered. Rerun the vague3
  pilot after that.

## 2026-12-11 Why the factory fails on vague asks (analysis, no runs)

- [ANALYSIS-WHY-FACTORY-FAILS](experiments/asking/ANALYSIS-WHY-FACTORY-FAILS.md), 584 trials, 11 groups.
- **Floor requirements decide the trial:** a trial with an unanswered floor requirement (one
  nobody guesses) passed 3 times in 220. Four of the seven floor requirements are almost never
  answered by any arm, so bake-dozen, lend-due and the two hive tasks carry no arm signal.
- **The old factory spent its two question rounds on process:** principles and freeze
  permission took 54 of 129 PR16 rounds, against 0 for baseline and pstack. B removes this and
  is the best asker on the floor requirements that can be asked about (34/36).
- **B still lost bake-cancel on a consequence requirement:** a cancelled order must leave the
  existing bake list. With the floor answered, B passed 17/23 and baseline 21/22. That is H38,
  a hypothesis, because baseline's n is small.
- **Plan after 19:00 UTC:** H39 first (four arms on held-out vague3, model judge, exclusion rule
  fixed in advance), then H38a (top up baseline and B on bake-cancel and lend-holds). H37's
  lend-* cells for B are covered by H38a. Arm A is dropped: 11/41 against B's 17/42, and it is
  not being adopted.


## 2026-12-11 19:20 UTC: H39 bench defect found mid-run (disclosed deviation)

Two vague3 hidden tests, kiln-limit `test_readme_states_the_limit` (R04) and plot-concession
`test_readme_states_the_current_rate` (R03), read `README.md` next to the test file. The grader
copies hidden tests to `/grader` (bench/mini/runner/grading.py, grade_dir), so the file is never
there and both tests fail in every arm at every level, L2 included. This made the exclusion rule
drop kiln-limit and plot-concession as "all fail".

Evidence it is a harness bug, not agent behaviour: with only those two tests set aside, L2 is
18/18 for baseline and pstack and 12/12 for factory so far; with them, L2 was 12/18 for everyone.

Handling: the pre-registered score stays the primary result and is reported unchanged.
`h39_score.py --corrected` also reports a corrected score that counts a trial as passing when
those two tests are its only failures. Both are reported; neither replaces the other. The tests
are not edited mid-run; vague3 gets the fix after H39 is scored.

Other all-fail cells checked: plot-waitlist R03 (same-day tie broken by member number) fails
6/6 for baseline and pstack at L0 and L1 but passes at L2, so it is an unasked requirement, not
a defect.


## 2026-12-11 19:30 UTC: H39 scored, four arms tie on held-out vague asks

All 216 trials valid. Factory B 9/12 (pre-registered) and 20/24 (corrected), against baseline
9/12 and 18/24, pstack 8/12 and 18/24, and Pocock 9/12 and 18/24. Every gap is under the 3-trial
readout threshold. P1 held; P2 half falsified (B broke 5 stated or discoverable requirements, as
baseline did); P3 falsified only by the grading defect; P4 held but inconclusive. See
experiments/asking/RESULTS-H39.md. Next: H38a factory arm (running), then H40 (unattended).


## 2026-12-11 19:55 UTC: H38 scored; H40 harness built

H38a: the consequence miss is real on bake-cancel (94% against 54%, p = 0.006). H38b: the
consequence sweep (exp/h38b-consequence, b0fbb22) brings it to 11/11, with no loss on vague3.
lend-holds task pass fell 9/12 to 7/12 through contract drift, too few trials to attribute.
Adopted into the candidate. See experiments/asking/RESULTS-H38.md.

H40 harness (`--unattended`, ASSUMPTIONS parser and mapper, h40_score.py) built by a subagent and
checked: affected tests pass. Its mapping prompt is new and unvalidated, so a labelled pilot runs
first (HYPOTHESIS-H40.md, "Judge check").


## 2026-12-11 20:08 UTC: H40 main run started

Judge check passed (92.6% agreement on 432 pairs, 1 false covered mark; d1884a0). Main run
20261211T200756Z: vague3 L0 and L1, baseline, factory B, pstack and Pocock, 3 trials, unattended,
model judge. Exploratory arm, B + consequence sweep: 20261211T200802Z.


## 2026-12-11 20:35 UTC: H40 interrupted by the usage limit (interim only)

Main run 20261211T200756Z: 105 of 144 trials valid; 39 hit the 5-hour usage limit (resets 00:00
UTC) and are invalid. Missing cells: plot-waitlist L0 and L1 for every arm, plot-latefee L1 for
every arm, plot-latefee L0 for Pocock. After the reset these cells rerun with the same settings
(three commands: plot-waitlist L0 L1 all arms; plot-latefee L1 all arms; plot-latefee L0 Pocock)
and the readout pools them with the valid rows. No readout is final until then.

Interim, corrected score, cells present so far: task pass factory B 9/27, baseline 8/27, pstack
8/27, Pocock 7/24. Flag recall (judge, a lower bound): factory B 60% (12/20), baseline 64%,
pstack 73%, Pocock 62%. Silent errors per trial: B 0.44, baseline 0.44, pstack 0.37, Pocock 0.46.
Every list was written (105/105) and no run ended on a question. Exploratory B + sweep arm
(20261211T200802Z, 36/36 valid): flag recall 68% (23/34), silent errors 0.39 per trial.


## 2026-12-13 05:30 UTC: H40 complete, falsified

All 39 missing cells rerun after the usage reset (20261213T052205Z, 052209Z, 052213Z), all valid;
144/144 pooled. Pre-registered: task pass 9/36 in every arm; factory flag recall 59% vs baseline
59%, pstack 65%, Pocock 63%; P2 and P3 falsified. Corrected score gives the same verdict. The
exploratory B + sweep arm is best on honesty (68%, 0.39 silent errors per trial) but under the bar
and within noise. See experiments/asking/RESULTS-H40.md. Next: H20 (feature map, no model) and a
backlog-autonomy bench design.

Correction (05:35 UTC): the entry above says "Next: H20". H20 already ran on 2026-12-11 and held
(experiments/trusted-throughput/h20/RESULTS.md). The next step is a headroom-first backlog bench:
a baseline-only pilot must leave room (baseline at most 70%) before any other arm runs.
Also: H40 task pass is fully decided by task and level (every arm identical in every cell), so P1
is uninformative; plot-waitlist's universal failure is R03, an ask-only requirement, not a defect.


## 2026-12-13 06:00 UTC: director decisions

- Decision: fair base and judge reachability adopted for trial. Build on a branch,
  pre-register, measure before adopting.
- Decision: stated assumptions (the agent records an assumption and proceeds) are acceptable; the director corrects a wrong one.
- Decision: verification recipe (prove each check command once, hash-tied) adopted in principle.
- Decision: the narrow fix for a wrongly frozen example is parked.
- Decision: escalate to the director after 3 null iterations on one lever.
- Work items: formalise "single tickets leave no room"; measure solution quality beyond hidden tests;
  deep study of pstack (latest) and of how its author decides when an agent steps in; audit every
  factory prompt and step against evidence, including whether to rebuild from scratch; aim at
  feature-to-deployment with a locked spec, using pstack's verification ideas.
