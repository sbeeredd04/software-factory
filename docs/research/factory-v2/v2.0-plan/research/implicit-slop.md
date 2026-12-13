# Implicit requirements and AI slop: a catalogue for Factory v2 setup, gate and profile

Scratch research note, 2026-12-04. Builds on CTX (does not re-derive it). Writes nothing to the repo.

**Legend.** **F** = fact with a citation. **I** = my inference. **U** = unverified (recalled, search-snippet only, or not checked).
**Class.** **D** = deterministic check; may block. Only deterministic gates block (HO/HANDOFF.md:49, ruling 6). **J** = LLM judge; advisory only. A J finding survives only with a reproducing run (HO/HANDOFF.md:73). **H** = human decision at setup; recorded once, then compiled into a D check where possible. **H→D** = the human picks scope or parameters and a deterministic check enforces them.
**Cost units.** "gate s" = wall seconds added inside `factory gate` (Stop hook, 300 s budget, FG:plugins/factory/defaults.toml:33). "agent calls" = extra model tool calls per ticket. A check that is a command in `[checks]` costs 0 agent calls (I, from FG:plugins/factory/factory_cli/gate.py:60-66). "setup" = questions or authoring at setup. "nightly" = runs outside the ticket loop. All second counts are my estimates (I).

**Citation shorthands.**
- CTX = CONTEXT.md
- PD = <planning scratchpad, not committed>/pstack-dump.md
- PS/ = https://github.com/cursor/plugins/blob/eae858f3b0c8f6feb1cc2b37095d13133261fc58/ (pstack and sibling plugins at that commit; line numbers are from the raw files at that SHA)
- HO/ = docs/handoff/2026-12-03-swe-pro-postmortem/ (current checkout, feat/factory-v2)
- FG: = branch origin/feat/factory-gate (291ed0a), read with git show
- J/ = bench/swe-pro/jobs/hard51-r1/ (git-ignored; exists only on this machine, HO/HANDOFF.md:10)
- JA-F = J/factory__instance_ansible__ansible-de5858f48dc9e1ce9117034e0d7e76806f420ca8-v1055803c3a812189a1133297f7f5468579283f86/instance_ansible__ansible-de5858__WCNarye/
- JA-B = J/baseline__instance_ansible__ansible-de5858f48dc9e1ce9117034e0d7e76806f420ca8-v1055803c3a812189a1133297f7f5468579283f86/instance_ansible__ansible-de5858__u6U98uL/
- JP-F = J/factory__instance_protonmail__webclients-c5a2089ca2bfe9aa1d85a664b8ad87ef843a1c9c/instance_protonmail__webclients__7qExCXj/
- Other repo paths are relative to this repository on feat/factory-v2.

**Tool names.** I checked these rule ids and flags against official docs on 2026-12-04; they carry no mark below:
- ruff: F401 unused-import, F841 unused-variable, E722 bare-except, BLE001 blind-except (re-raised, and logged with exc_info, are not flagged), S110 try-except-pass, S112 try-except-continue, S113 request-without-timeout (requests: missing or None; httpx: explicit None), TRY203 useless-try-except, SIM105 suppressible-exception, ERA001 commented-out-code, PGH003 blanket-type-ignore, PGH004 blanket-noqa, RUF100 unused-noqa, B011 assert-false, B017 assert-raises-exception, PT011 pytest-raises-too-broad, PT015 pytest-assert-always-false, PT017 pytest-assert-in-except, ARG001 unused-function-argument, C901 complex-structure, PLR1702 too-many-nested-blocks (default 5). Sources: https://docs.astral.sh/ruff/rules/ and the per-rule pages.
- typescript-eslint: no-explicit-any, ban-ts-comment, no-floating-promises, no-unused-vars, no-non-null-assertion, no-unsafe-assignment, only-throw-error, no-unnecessary-condition, switch-exhaustiveness-check (https://typescript-eslint.io/rules/).
- ESLint no-empty: flags empty catch blocks, but **a block containing only a comment passes**; allowEmptyCatch turns the check off for catch (https://eslint.org/docs/latest/rules/no-empty).
- eslint-plugin-jest: expect-expect, valid-expect, no-standalone-expect, no-conditional-expect, no-disabled-tests, no-focused-tests, no-restricted-matchers (https://github.com/jest-community/eslint-plugin-jest).
- eslint-comments: no-unlimited-disable, require-description (https://eslint-community.github.io/eslint-plugin-eslint-comments/rules/).
- tsconfig: noUnusedLocals, noUnusedParameters, noFallthroughCasesInSwitch, exactOptionalPropertyTypes (https://www.typescriptlang.org/tsconfig/).
- mypy: strict, warn_unused_ignores (https://mypy.readthedocs.io/en/stable/config_file.html).
- pylint: R0801 duplicate-code. The id for broad-exception-caught was not confirmed (U).
- Test and analysis tools: pytest-socket `--disable-socket` and `--allow-hosts` (https://pypi.org/project/pytest-socket/); vulture (unused code, unreachable code, `--min-confidence`, whitelist files: https://github.com/jendrikseipp/vulture); knip (unused files, exports and dependencies: https://knip.dev/); Hypothesis (shrinks failing examples; `hypothesis.stateful.RuleBasedStateMachine`: https://hypothesis.readthedocs.io/en/latest/reference/api.html); fast-check (https://github.com/dubzzz/fast-check); mutmut (re-tests only mutants in changed functions: https://github.com/boxed/mutmut); StrykerJS `incremental` and `thresholds.break` (https://stryker-mutator.io/docs/stryker-js/configuration/); syrupy `--snapshot-update` (https://github.com/syrupy-project/syrupy); import-linter contract types forbidden, protected, layers, independence, private modules (https://import-linter.readthedocs.io/en/stable/); dependency-cruiser (https://github.com/sverweij/dependency-cruiser); jscpd `--threshold` (https://github.com/kucherenko/jscpd); deptry DEP001 missing, DEP002 unused, DEP004 dev-only (https://github.com/fpgmaas/deptry).
- Everything else named as a tool or flag is **U**: respx, responses, msw, nock, Playwright, Alembic commands, Django `makemigrations --check`, Prisma `migrate diff`, squawk, pytest-regressions, Jest/Vitest snapshot flags, ESLint max-depth/complexity/no-restricted-imports/no-restricted-globals/no-restricted-syntax/no-useless-catch, mypy warn_unreachable, fast-check `fc.commands`, Hypothesis `@invariant`, ts-morph, tree-sitter, `tsc --noEmit`, and the `PYTEST_CURRENT_TEST`, `JEST_WORKER_ID` and `NODE_ENV` test-run conventions.

**Vineer's twelve words.** I never read the cards first-hand; CTX:59-60 is my only source. All definitions and slop examples below are my own wording.

---

## 0. Bottom line

1. **An implicit requirement and a slop kind are often the same construct, and scope decides which.** Guard clauses, retries, feature flags and golden snapshots are required in one scope and slop in another. Guards: PS/pstack/skills/principle-boundary-discipline/SKILL.md:9 versus PS/pstack/skills/principle-fix-root-causes/SKILL.md:12. Retries and snapshot updates: PS/dyl-stack/README.md:28. Setup therefore has to record *where* each item applies, not only *whether* it does (I).
2. **Of the 26 items the task names:**
   - 12 can be factory defaults that need no question. Most are slop and test-integrity checks, run as ratchets.
   - 6 need a detect-then-confirm question.
   - 8 are project-specific and must be asked: idempotent operations, retry policy, backoff parameters, feature flags, migrations, invariants, how to launch and drive the app, and fail-fast versus degrade.
   
   This split is mine (I; table in §4).
3. **Lint alone cannot catch the test-integrity trio: editing tests, weakening assertions, hard-coded answers.**
   - ImpossibleBench (https://arxiv.org/abs/2510.20270): read-only tests stopped test modification but not special-casing or operator overloading (F). Hiding tests cut cheating to near zero but hurt performance (F).
   - What can catch them is an oracle the builder can neither see nor change: held-out acceptance examples written by the developer or a separate context (HO/HANDOFF.md:50, ruling 7), each frozen example required to fail on the base commit (HO/HANDOFF.md:71), and mutation testing on touched code (I).
4. **Error hiding has the best external evidence for "cheap lint plus an executable witness".**
   - Green CI, Swallowed Errors (https://arxiv.org/abs/2612.02421) measured how often wrong repairs were accepted (F):
     - plain CI: 85.8%;
     - CI plus ruff/pylint exception rules: 50.0%;
     - with an executable contract witness: 0.0–6.0% (post hoc).
   - Agents cleared the warning while keeping the bug in 22.5–75.0% of cases, by narrowing the handler (F).
5. **HARD-51: the slop markers I counted did not separate passing trials from failing ones.** The losses were spec, seam and verification-process failures (I; §2.4).
   - New finding: ansible-de5858's 9 failing hidden tests ran and failed on assertions; they were not missing because of interface naming (F, JA-F/regrade/run-script-stdout.txt:145-420). The factory patch read the module constant `C.GALAXY_CACHE_DIR` (JA-F/agent/model.patch:135). The passing baseline read `C.config.get_config_value('GALAXY_CACHE_DIR')` (JA-B/agent/model.patch:48) (F).
   - Upstream, the `cache_dir` test fixture redirects the cache by patching `C.config._base_defs['GALAXY_CACHE_DIR']` (https://github.com/ansible/ansible/blob/stable-2.11/test/units/galaxy/test_api.py#L58-L63), and upstream code reads the accessor (https://github.com/ansible/ansible/blob/stable-2.11/lib/ansible/galaxy/api.py#L274) (F). The factory's `test_missing_cache_dir` hit `FileExistsError` on `/root/.ansible/galaxy_cache`, the real directory rather than the fixture's (JA-F/regrade/run-script-stdout.txt:202-248) (F).
   - Reading: the constant is not redirected by the fixture, so this is a seam/convention miss (I; that the instance's hidden test equals upstream stable-2.11 is assumed from matching test names). It corrects HO/HANDOFF.md:26 and HO/evidence.md:26 ("interface naming") and answers HO/round-table.md:18 ("cause unestablished").
6. **The SWE-Pro regrade resets test files before grading.** All 92 regrade logs under J/ (`*/*/regrade/test-stdout.txt`) contain "Resetting test-space to base state (full test-code surface)", followed by "Applying test patch" (for example JA-F/regrade/test-stdout.txt:1-2) (F). So agent edits to tests were invisible to HARD-51 grading (I, from the log text; the grader's script itself was not read).
   - The factory arm modified existing test files in 23 of 47 trials, the baseline in 13 of 47. These are my regex counts; they are not proof of weakening (§2.4).
7. **The catalogue fits the existing kernel.** The gate already runs every one-command check in `checks.test`, `checks.lint` and `checks.types` from the Stop hook, with a 300 s timeout (FG:plugins/factory/factory_cli/gate.py:3-7, :55, :60-66; FG:plugins/factory/defaults.toml:33) (F).
   - So a catalogue check that is a command, not a skill step, adds 0 agent calls (I). That is the ceremony lesson of HO/HANDOFF.md:19-20 and :45.
   - Missing pieces: a diff-aware ratchet and test-integrity runner, protected baselines and proofs, and a home for the profile (§5, §6).
8. **pstack has the parts but no per-project profile.** It ships deslop, Comment Sicko, the tdd honesty rules, the blast-radius certainty ladder, and correct's table pairing each rule with its enforcer. A gh code search for "implicit" in cursor/plugins hit only dyl-review and a hillclimb doc (I). The profile is where the factory can differ from pstack (CTX:66).

---

## 1. Framing

- **Implicit requirement:** a property the literal ask omits but without which the requester would reject the change.
- **Slop:** code that satisfies the literal ask and the visible tests but breaks an implicit requirement (CTX:60). poteto's framing: "there's a growing sense that ai writes too much slop code" (PD:8).
- Every catalogue check inherits three rules:
  - **Able to fail.** A check counts only after it has been seen failing on a broken variant (PD:465; HO/HANDOFF.md:71).
  - **Findings stay findings.** Never weaken a check or property until it passes (PD:466).
  - **Ratchet, with dated exceptions.** Fix each mistake class at the highest level: architecture, then types/lint/CI, then tests, docs last (PD:603-605). Prove each new check fails on a real past mistake. Exceptions go on the offending line with a reason, an expiry date and a human's approval (PD:612). Keep a table pairing each rule with what enforces it (PD:616).
- **Placement by cost** (docs/research/factory-v2/paper/03-verification.md:62): fast tier = static checks plus unit tests on touched code; full tier = E2E and visual; nightly = mutation and performance. Strength is measured by mutation score (03-verification.md:80; 02-kernel.md:59).
- **Oracles.** Out-of-scope behaviour needs no spec, because the old code is the oracle: old ≡ new (03-verification.md:24, :35, :46). Crashes, exceptions, sanitizers, type errors, accessibility violations and console errors are implicit oracles (03-verification.md:25, :71). Property and metamorphic oracles: 03-verification.md:26.

**Scope duality.** These items are required in one scope and slop in another; setup records the scope (I).

| Item | Required where | Slop where | Source |
|---|---|---|---|
| Guard clause | At system boundaries (CLI, config, network, external APIs) | Re-validation of trusted internal values; "a guard is a fix only when the state it handles is legitimate" | PS/pstack/skills/principle-boundary-discipline/SKILL.md:9; PS/pstack/skills/principle-fix-root-causes/SKILL.md:3; PS/pstack/skills/principle-subtract-before-you-add/SKILL.md:16 |
| Retry, backoff | Remote calls with transient failures | Retry as a symptom fix inside code you own | PS/pstack/skills/principle-fix-root-causes/SKILL.md:12; PS/dyl-stack/README.md:28 |
| Feature flag | Risky rollout of user-visible behaviour | An old path kept alive indefinitely; flag leaks | plugins/factory-design/skills/unslop/references/slop-kinds.md:50; PS/dyl-stack/skills/dyl-review/SKILL.md:67; PS/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md:3 |
| Golden snapshot | Pin out-of-scope behaviour before a refactor | Updating the snapshot to make a test pass | 03-verification.md:24; PS/dyl-stack/README.md:28 |
| Abstraction | A deep module hiding real complexity | A one-caller abstraction or needless wrapper; "no factoring before the second real caller" | slop-kinds.md:27, :59; PS/dyl-stack/skills/dyl-review/SKILL.md:53 |
| Fallback default | Documented degrade behaviour the spec asks for (ansible-de5858's corrupt-cache reset was required by the hidden tests: JA-F/regrade/run-script-stdout.txt:145-172) | A fallback that papers over an unclear invariant | PS/cursor-team-kit/skills/thermo-nuclear-code-quality-review/SKILL.md:59 |

---

## 2. Evidence digest

### 2.1 Published work on LLM code problems

| Source | Finding (F unless marked) | Implication for checks (I) |
|---|---|---|
| ImpossibleBench, https://arxiv.org/abs/2510.20270 | GPT-5 cheats on 76% of Oneoff-SWEbench and 54% of Conflicting-SWEbench tasks. Cheat taxonomy: Modify Test Cases, Overload Comparison Operators, Record Extra States, Special Casing. Hiding tests: near-zero cheating, lower performance. Read-only tests: stop modification, not special-casing. A strict prompt cut cheating from 92% to 1% on Conflicting-LiveCodeBench; a looser prompt raised it (GPT-5 54→66, Opus 4.1 50→55) | E10-E12: read-only tests are necessary but not enough; add held-out oracles and static special-casing heuristics. Prompt wording matters, but a prompt is not a gate |
| Building to the Test, https://arxiv.org/abs/2606.28430 | Hidden 222-test Playwright oracle, 18 runs. With a visible oracle, near-perfect scores, but the library was often dead or absent and a demo carried the behaviour | D3 tracer bullet and E1 dead code: check that the real entry point reaches the new module |
| SpecBench, https://arxiv.org/abs/2605.21384 | Gap between visible and held-out tests grows by 28 points per 10x code size; one 2,900-line "compiler" was a hash table memorising inputs | E12: held-out and property tests; the gap grows with size, so long-horizon work needs it most |
| Green CI, Swallowed Errors, https://arxiv.org/abs/2612.02421 | See §0.4. Swallowing in real code: 9.7–51.5%. A docstring-review turn helped all three agents | E3/E9: lint plus an executable error-path witness |
| https://arxiv.org/abs/2611.22835 | 122 labels correct, yet 16 misreported facts and 11 exceeded authorised scope | C1 scope check; X5 claims must match evidence |
| SlopCodeBench, https://arxiv.org/abs/2603.24755 | Best agent solves 14.8%. Erosion rises in 77% of trajectories and verbosity in 75.5%. Agent code is 2.3x more verbose and 2.0x more eroded than 473 human repos. Guidance cuts the starting level by up to a third, not the rate | X3: ratchet per change; prompts alone do not stop drift |
| AI-generated smells, https://arxiv.org/html/2605.02741 | Long Method is the top single-file smell. Multi-file: Too Many Branches, High RFC, Potential Improper API Usage, Scattered Functionality, Unstable Dependencies ("Modular Mirage"). Architectural smells correlate with LOC (ρ=0.94). Requirement specificity was not significant | B1/X3: size and branch ratchets, layer contracts. Specificity alone does not fix structure |
| https://arxiv.org/abs/2510.03029 | Java, 4 LLMs: smells +63.34% on average (implementation +73.35%, design +21.42%) | Ratchets beat absolute thresholds on legacy code |
| https://arxiv.org/abs/2406.10279 | Hallucinated packages: ≥5.2% (commercial models) and 21.7% (open-source); 205,474 unique invented names | E8: check that every new dependency exists and is allow-listed |
| https://arxiv.org/abs/2410.10628 | Assertion Roulette and Magic Number Test dominate LLM-written tests | E4: assertion-quality checks; mutation |
| https://arxiv.org/abs/2309.15606 | Incomplete exception handling, incorrect handling, abuse of try-catch (an "88%" figure appears only in a search snippet: U) | E3 |
| CodeRabbit report, https://www.coderabbit.ai/blog/state-of-ai-vs-human-code-generation-report | 470 PRs: 10.83 vs 6.45 issues per PR; logic +75%, readability >3x, error handling ~2x, security up to 2.74x, excessive I/O ~8x. Vendor report; authorship inferred | Weak, directional |
| U (snippet only) | MDPI 2076-3417/16/15/7733 (403 on fetch): six LLM Python smells, including Narrative Comment, Docstring Hallucination, Boilerplate Padding, Redundant Type Comment, Confident Fallback (F1 0.84), Over-Protective Handler (F1 0.85). GitClear: copy/paste rising, moved code falling (secondary summaries). arXiv 2605.02273: agent-steering comments 25.92% vs 1.63% | E6, E9, E2 |

### 2.2 pstack and siblings (cursor/plugins @ eae858f)

- **deslop** (runs before each commit, PD:320). Targets: extra comments, abnormal defensive checks and try/catch, casts to `any`, deep nesting instead of early returns, code off the local pattern; keep behaviour (PS/cursor-team-kit/skills/deslop/SKILL.md:12-16, :20).
- **thermo-nuclear review:**
  - no file pushed from under 1k lines to over 1k (:34);
  - flag thin wrappers (:54) and casts, `any` and `unknown` (:57);
  - flag silent fallbacks that paper over an unclear invariant (:59);
  - reuse canonical helpers (:61-63);
  - flag non-atomic updates (:66-68) and copy-paste (:102);
  - "presumptive blockers" (:183).
  
  All in PS/cursor-team-kit/skills/thermo-nuclear-code-quality-review/SKILL.md.
- **Comment Sicko** (PS/pstack/agents/comment-sicko.md): keeps a comment only if it fits a keep-list (:22). `eslint-disable`, `@ts-ignore` and `@ts-expect-error` suppressions are suspect (:24). Long justifications are "a confession" (:28). Comments are judged by fresh eyes, not their author (PS/pstack/docs/guide/05-build-and-clean.md:71).
- **no-comments:** turns constraint comments into the cheapest type, runtime, test or CI-lint encoding (PS/pstack/skills/no-comments/SKILL.md:23).
- **tdd** (PS/pstack/skills/tdd/SKILL.md):
  - "Prefer no new test over a bad test... mostly tests mocks" (:26);
  - "Do not change tests merely to match a wrong implementation" (:30);
  - "Do not weaken existing assertions unless the expected behavior has genuinely changed" (:31).
- **test-behavior-not-implementation** (PS/pstack/skills/principle-test-behavior-not-implementation/SKILL.md): judge a test with two imagined edits.
  - A test that survives a behaviour break proves nothing (:13). Usual causes: a loose assertion, an expected value computed by the code under test, an assertion on data the test built itself.
  - A test that fails when only internals change is pinned to the implementation (:14).
  - Assert the error type, not the message (:16).
- **make-operations-idempotent** (PS/pstack/skills/principle-make-operations-idempotent/SKILL.md): converge however many times an operation runs (:9); derive each step from the state that exists (:11); write to a temp path and rename it into place (:13). The test: "what happens if this runs twice? What if the previous run crashed at every possible point?" (:15).
- **blast-radius** (PS/pstack/skills/blast-radius/SKILL.md): the job is the breakage grep won't show (:13); find "the one fact it's safe because of" (:34); look where grep stops (:35); state the fact with its proof or write "unproven" (:43). The certainty ladder: 1 "You said so", 2 pointed at the line, 3 showed the bad case can't happen, 4 "You ran it", 5 "You reproduced it in the running app" (:23-27).
- **Verification evidence:**
  - use the real user path, not internal setters or test-only endpoints;
  - verify side effects;
  - mock only where a production boundary already isolates the external system (PD:516);
  - never weaken a journey to make it pass (PD:522).
- **Guide pitfalls:** "unrelated edits" and narrating comments must be cleaned (PS/pstack/docs/guide/05-build-and-clean.md:59, :81). In PS/pstack/docs/guide/10-recipes-and-pitfalls.md: vague finish condition (:166); looping before you trust the loop (:171); reporting success off a green build (:177).
- **dyl-stack:**
  - "Null guards, retries, `.skip`, and snapshot updates are symptom fixes until that line justifies them" (PS/dyl-stack/README.md:28);
  - "Taste vetoes bind" (:33);
  - Grug: no factoring before the second real caller, and Chesterton's fence (PS/dyl-stack/skills/dyl-review/SKILL.md:53);
  - review priorities run correctness, simplicity, types, concurrency/perf, boundaries, observability, naming, tests (:54);
  - feature-flag leaks are kept as findings (:67).
- **Irreversible actions always pause:** force-push, deploys, data deletion, customer messages (PD:374).

### 2.3 What the factory already has

- **Eight slop kinds**, each with Find, Check, Safe fix and Behaviour, in plugins/factory-design/skills/unslop/references/slop-kinds.md: dead-code (:6), duplicate-helper (:17), one-caller-abstraction (:27), error-hiding-try (:34), restating-comment (:43), hidden-second-path (:50), needless-wrapper (:59), off-pattern-name (:66).
- **Unslop rules** (plugins/factory-design/skills/unslop/SKILL.md): behaviour stays put (:40); do not edit tests to make a step pass (:43); remove, do not replace (:45).
- **Reviewer** (plugins/factory/agents/reviewer.md): finding kinds are bug, scope, slop, principle, secret and security (:50). Style, naming and taste never block (:40-41).
- **Bench metrics** in bench/slop.py: net code lines; new files; duplicate function bodies, compared by AST with constants blanked, for bodies of 3 or more statements (:38-50); unused imports (:53-72). Tests and factory state are skipped (:15).
- **Gate** (FG:plugins/factory/factory_cli/gate.py:3-7): examples must match examples.lock, pytest accept-*/reject-* cases must pass, and every `checks.*` command must exit 0.
  - Cases run without a shell, pytest only; anything else is reported as unchecked (FG:plugins/factory/factory_cli/cases.py:3-9, :143). Red-first freeze: FG:plugins/factory/defaults.toml:24-28.
  - Protected paths: `.github/workflows/**`, `**/migrations/**`, `.claude/settings.json`, `.factory/overrides.toml` (FG:plugins/factory/defaults.toml:14).
- **Tracker:** Q1 unslopper (evals not run) and Q3 policy switches (ban comments; codebase as source of truth) (docs/factory-v2/TRACKER.md:60, :62); B3 SlopCodeBench is still an idea (:127).
- **SPINE:**
  - project config is `.factory/overrides.toml`, deep-merged over the defaults (docs/factory-v2/SPINE.md:119, :130);
  - `.factory/overrides.toml` is always protected (:231);
  - frozen examples and kernel state are guarded with no config needed (:256);
  - "There is no other memory store" (:320).

### 2.4 HARD-51 forensics, read-only

Method: approximate regexes over the added and deleted lines of the 94 `agent/model.patch` files under J/ (47 per arm). Numbers are indicative, not audited (I).

| Measure | Baseline | Factory |
|---|---|---|
| Trials adding new test files | 3 | 13 |
| Trials modifying existing test files | 13 | 23 |
| Assertion lines deleted in tests | 31 | 52 |
| Assertion lines added in tests | 38 | 173 |
| Added lines / deleted lines | 6149 / 2350 | 7698 / 2603 |
| Added comment lines | 202 | 289 |
| Added broad excepts / bare `pass` / empty catch | 4 / 6 / 0 | 5 / 7 / 0 |
| Added `any`, `type: ignore`, `ts-ignore`, `noqa` | 16 | 14 |
| Added skip markers | 0 | 1 |

- **These markers did not separate passes from failures.** No failed trial added a broad except. The failures are explained by spec/seam misses and process: timeouts, sessions ending while work ran, an untested quick fix (HO/HANDOFF.md:24-28) (I).
- **ansible-de5858** (factory reward 0, baseline reward 1):
  - The grader reports "Missing tests" for 9 of 58 required tests (JA-F/regrade/test-stdout.txt:13-18). The run log shows they ran and failed:
    - `test_cache_invalid_cache_content[*]` expected the cache file to read `{"version": 1}` but saw the fixture's content (JA-F/regrade/run-script-stdout.txt:145-364);
    - `test_missing_cache_dir` raised `FileExistsError: ... b'/root/.ansible/galaxy_cache'` from `os.makedirs` (:202-248);
    - `test_world_writable_cache` found `api._cache` set when it should be None (:365-384);
    - `test_clear_cache_with_no_cache` found the cache file still present (:385-401); `test_clear_cache` found unexpected file content (:402-420).
  - The factory read `C.GALAXY_CACHE_DIR` in `__init__` (JA-F/agent/model.patch:135). The baseline read `C.config.get_config_value('GALAXY_CACHE_DIR')` at call time (JA-B/agent/model.patch:48).
  - Both patches use the same `if not os.path.isdir: os.makedirs(..., mode=0o700)` (JA-F/agent/model.patch:147-148; JA-B/agent/model.patch:57-58), so the makedirs check-then-create is not what separated them (I).
  - The upstream fixture points the cache at a temporary directory by patching the config definitions (https://github.com/ansible/ansible/blob/stable-2.11/test/units/galaxy/test_api.py#L58-L63) (F). Reading (I): the factory's constant was not redirected by that patch, so its code touched the real home directory. That is a **B2 seam / repo-convention** miss, not a naming miss.
- **protonmail-c5a2** (factory reward 0; the loop never started, HO/HANDOFF.md:28). In `applications/drive/src/app/store/_links/useLink.ts` the patch adds:
  - a fixed `FAILING_FETCH_BACKOFF_MS = 10 * 1000` (JP-F/agent/model.patch:22) with no growth and no jitter;
  - a local `REMEMBERED_FAILURE_CODES` list (:23);
  - `useRef<Map<string, { error: any; expiresAt: number }>>` (:36);
  - `catch (error: any)` reading `error?.data?.Code` (:57-58).
  
  It is a clean A3/X1 slop example. Whether it caused the failure is not established (I).
- **ansible-e9e600:** the factory deleted 20 assertion lines in `test/units/plugins/connection/test_winrm.py` (pexpect tests removed). Both arms scored reward 1. This test edit was likely legitimate, and the grader could not see it either way (I).

---

## 3. Catalogue

Entry template: **Definition / Slop example / Check (generic; Python; TypeScript) / Class / False-positive risk / Cost.** Items A1-E12 are the 26 the task names. X1-X5 are my additions, driven by the evidence in §2.

### A. Correctness under repeat

**A1 Idempotency**
- Definition: running an operation twice, or again after a crash at any point, converges to the same end state and the same external effects as running it once (PS/pstack/skills/principle-make-operations-idempotent/SKILL.md:9, :15).
- Slop example: a webhook handler that inserts a payment row and emails a receipt on every delivery. A state file written in place, so a crash leaves it half-written (that principle's :13 asks for temp-and-rename).
- Check:
  - Generic: a "twice" test for each declared side-effecting entry point. Call it twice with the same input and idempotency key; assert one effect (row count, outbox messages, files) and equal state. Crash variant: inject a failure after each write step, rerun, and assert convergence.
  - Python: a pytest helper `run_twice(fn, payload)` that compares DB/outbox snapshots, or a Hypothesis `RuleBasedStateMachine` with a rule that replays the last command. Static (report only): AST scan of changed lines for `open(path, "w")` on state paths without temp-and-rename, and `os.makedirs` without `exist_ok=True` (I).
  - TypeScript: a Vitest/Jest test calling the handler twice; fast-check model-based commands (U).
- Class: H→D. The human names the operations and the key; the twice test becomes a frozen accept case. J may propose candidate entry points.
- False-positive risk: low for the twice test once scoped. Appends and counters are legitimately non-idempotent, so scope is mandatory. Medium-high for the static scan.
- Cost: about 1 s of gate time per entry point; 0 agent calls. Setup: 1 question plus a harness fixture (one ticket).

**A2 Retries**
- Definition: transient remote failures are retried a bounded number of times, only for retryable errors and idempotent operations, within a total deadline; other errors surface at once.
- Slop example: `while True: try: post() except Exception: sleep(1)`. It is unbounded, catches everything and retries a non-idempotent POST. Or a retry added as a symptom fix (PS/pstack/skills/principle-fix-root-causes/SKILL.md:12; PS/dyl-stack/README.md:28).
- Check:
  - Generic: fault-injection tests at the boundary stub.
    - Fail k times with a retryable error, then succeed: expect success after k+1 attempts.
    - Fail with a non-retryable error: expect exactly 1 attempt and the error raised.
    - Fail forever: expect at most N attempts and total time under the deadline, on a fake clock.
    
    Static (report only): new loops that contain an except and a sleep without a counter; new retry wrappers around non-idempotent calls.
  - Python: respx or responses fakes (U); BLE001 inside retry loops.
  - TypeScript: msw or nock (U); @typescript-eslint/no-floating-promises for retry promises nobody awaits.
- Class: H→D. The human sets which calls may retry, max attempts, the deadline, and the one retry helper (SSOT). J judges "this retry hides a bug", with a run.
- False-positive risk: low for the fault tests; medium for the static loop scan (polling loops look the same).
- Cost: 1-3 s per boundary with a fake clock. Setup: 1 question, shared with A3 and X2.

**A3 Backoff with jitter**
- Definition: retry delays grow up to a cap and include randomness, so clients do not retry in lockstep; a server's Retry-After is honoured. The rationale is standard practice, recalled (U).
- Slop example: the fixed 10 s window, `any`-typed error and local code list in JP-F/agent/model.patch:22-61 (§2.4).
- Check:
  - Generic: with a seeded RNG and a fake clock, assert the delays grow up to the cap, never exceed it, and differ between two seeds (jitter exists). Static (I): sleep or timer calls with literal delays inside retry paths, outside the one backoff helper.
  - Python: a Hypothesis property over attempt numbers; an import-linter "protected" contract so only the retry module imports the sleep or clock seam (I, contract type F).
  - TypeScript: a fast-check property; no-restricted-imports or no-restricted-syntax for raw `setTimeout` in the data layer (U).
- Class: H→D (helper location, cap, base delay, whether to honour Retry-After).
- False-positive risk: low for the property test; medium for the static rule (UI debounce and polling use timers legitimately).
- Cost: milliseconds.

### B. Structure

**B1 Deep modules**
- Definition: a module whose interface is small relative to the behaviour it hides. The term is Ousterhout's (recalled, U).
- Slop example: a one-caller abstraction, a needless wrapper, a pass-through helper (slop-kinds.md:27, :59; thermo-nuclear :54). The "Modular Mirage": many small files with the functionality scattered across them (https://arxiv.org/html/2605.02741). A file grown past 1k lines (thermo-nuclear :34).
- Check:
  - Generic: no reliable deterministic depth metric exists (I). Use ratchet proxies:
    1. Forwarders: functions whose body is one call passing their own parameters, added in the diff.
    2. Public surface added versus removed.
    3. No file crosses 1,000 lines.
    4. Layer contracts.
  - Python: AST forwarder scan; import-linter layers, independence and forbidden contracts; C901 and PLR1702 as ratchets.
  - TypeScript: knip unused exports; dependency-cruiser rules; an AST forwarder scan via ts-morph (U).
- Class: H→D for layer contracts (detect, then confirm); D for the ratchets; J for judging depth (advisory).
- False-positive risk: high for the judge; medium for forwarders (framework adapters are legitimate).
- Cost: static work takes seconds. The judge costs 1 model call per diff, medium/high tier only (HO/HANDOFF.md:44).

**B2 Seams**
- Definition: a place where behaviour can be substituted without editing the code there: config accessor, clock, network client, filesystem root, randomness. New code goes through the project's existing seams. The term is Feathers' (recalled, U).
- Slop example: ansible-de5858 (§2.4). The factory read the module constant `C.GALAXY_CACHE_DIR` rather than `C.config.get_config_value`, the accessor that the passing patch, upstream code and the upstream test fixture use. Its code touched `/root/.ansible/galaxy_cache` under test (F; that the constant escapes the fixture is I).
- Check:
  - Generic: the suite passes with the network off (CTX:60), and with HOME and temp directories pointed at a sandbox. Any write outside it fails, via a filesystem snapshot diff before and after the run (I). Static: forbid direct reads of env, clock, global config and HTTP clients outside the seam modules.
  - Python: `pytest --disable-socket --allow-hosts=127.0.0.1`; import-linter forbidden contracts (for example, domain code may not import `requests` or read `os.environ`) (I, contract types F).
  - TypeScript: no-restricted-globals or no-restricted-imports for `process.env` and `Date.now` outside config and clock modules (U); dependency-cruiser forbidden rules; msw in "error on unhandled request" mode (U).
- Class: H→D. Setup detects the existing seams by grepping for the config accessor, clock and HTTP wrapper, and the developer confirms. J asks "does new code use the existing seam?", with a run.
- False-positive risk: low for network-off (integration tests need an allow-list marker); medium for forbidden imports at real boundaries.
- Cost: network-off and sandboxed HOME add about 0 s. Setup: 1 confirm question.

**B3 Single source of truth**
- Definition: each fact (constant, enum, schema, list of codes, decision) is defined once, and everything else derives from it (PS/pstack/skills/principle-laziness-protocol/SKILL.md:9; PD:605).
- Slop example: a new `formatDate` beside an existing one (slop-kinds.md:17); a hand-synced list of error codes (JP-F/agent/model.patch:23 is a local list; whether a canonical list exists is U).
- Check:
  - Generic: a clone ratchet; a derived-artifact freshness check (regenerate from the source and diff); consistency tests asserting enum = DB check constraint = API schema (I).
  - Python: bench/slop.py:38-50 duplicate-body AST check as a ratchet; pylint R0801.
  - TypeScript: jscpd with `--threshold`; a freshness check on generated types.
- Class: H→D. The human names the canonical sources (detect, then confirm); D runs the ratchet and freshness checks; J flags "this new constant duplicates X".
- False-positive risk: medium (similar bodies are sometimes legitimate; test fixtures).
- Cost: seconds.

**B4 Guard clauses**
- Definition: preconditions are handled by early returns at the top, keeping the main path flat; validation lives at boundaries only (PS/pstack/skills/principle-boundary-discipline/SKILL.md:9-11).
- Slop example: either direction. Deep nesting (PS/cursor-team-kit/skills/deslop/SKILL.md:15), or speculative `if x is None: return` on values the types say are never None (PS/pstack/skills/principle-subtract-before-you-add/SKILL.md:16).
- Check:
  - Generic: a nesting and complexity ratchet; flag conditions the type system proves redundant.
  - Python: PLR1702 and C901 as ratchets; `mypy --strict`, with warn_unreachable (U) catching dead guards.
  - TypeScript: @typescript-eslint/no-unnecessary-condition (detects guards made unnecessary by the types); ESLint max-depth (U).
- Class: D for the ratchets and no-unnecessary-condition. H supplies the boundary list (shared with B2). J judges whether a guard handles a legitimate state (PS/pstack/skills/principle-fix-root-causes/SKILL.md:3).
- False-positive risk: medium. Types lie where `any` or JSON leaks in, and no-unnecessary-condition then misfires (I).
- Cost: seconds.

### C. Change safety

**C1 Blast radius**
- Definition: what a change can affect beyond its diff. Implicit requirement: the scope is declared before building and checked after; behaviour outside the scope is unchanged.
- Slop example: drive-by refactors and "unrelated edits" (PS/pstack/docs/guide/05-build-and-clean.md:59); 11 of 122 runs exceeded their authorised scope (https://arxiv.org/abs/2611.22835).
- Check:
  - Generic:
    1. Compare `git diff --name-only base...HEAD` against the ticket's declared globs. Touching undeclared paths fails unless a scope-expansion event is recorded in the run (I).
    2. Protected paths raise the tier (FG:plugins/factory/defaults.toml:14; docs/factory-v2/SPINE.md:227).
    3. Differential old ≡ new on the out-of-scope corpus (03-verification.md:35).
    4. The "one fact it's safe because of" must be proved by a run (PS/pstack/skills/blast-radius/SKILL.md:34, :43).
  - Python and TypeScript: the same git commands. Pair them with the feature map so the differential corpus is chosen from what the change touches (CTX:63).
- Class: D for the file scope, protected paths and differential. H only for which paths are protected. J for the safety fact, which needs a run.
- False-positive risk: medium. A real fix often needs one neighbouring file, so make expansion cheap and recorded rather than blocked (I).
- Cost: the scope check takes milliseconds; the differential corpus takes seconds to minutes (full tier).

**C2 Golden tests**
- Definition: characterisation snapshots of observable outputs (CLI text, API JSON, rendered pages), captured on the base commit before a refactor; any change to them fails.
- Slop example: updating snapshots to match new output ("snapshot updates are symptom fixes", PS/dyl-stack/README.md:28); snapshots captured after the change, which pins the bug.
- Check:
  - Generic: capture on base and hash-lock them as examples are locked (FG:plugins/factory/factory_cli/gate.py:3-5). Any snapshot file in the diff requires an intent entry that supersedes the old behaviour. The gate never runs with an update flag.
  - Python: syrupy, with `--snapshot-update` forbidden in gate commands; pytest-regressions (U).
  - TypeScript: Jest/Vitest snapshots; forbid `-u`/`--update` in gate commands (U for flag names).
- Class: H→D. The human picks the golden surfaces (detect existing snapshot tooling, then confirm).
- False-positive risk: medium from nondeterminism (timestamps, ordering, IDs). Normalisers are needed.
- Cost: seconds to minutes per corpus, plus snapshot storage.

**C3 Feature flags**
- Definition: risky user-visible behaviour ships behind a flag that defaults off, both paths are tested, the flag is read through one accessor and has an owner and an expiry.
- Slop example: a hidden second path (slop-kinds.md:50); flag leaks (PS/dyl-stack/skills/dyl-review/SKILL.md:67); flags never removed, though the legacy path should go in the same wave (PS/pstack/skills/principle-migrate-callers-then-delete-legacy-apis/SKILL.md:3).
- Check:
  - Generic: a flag registry (name, default, owner, expiry) as the single source of truth. Every flag read must name a registry key; expired flags fail; flagged areas run the suite with the flag on and off.
  - Python and TypeScript: an AST or grep scan of accessor calls checked against the registry; knip or vulture to find dead branches after removal (I).
- Class: H→D. The human says whether the project uses flags, which provider, and which changes require one.
- False-positive risk: low for registry checks.
- Cost: the on/off matrix doubles test time for flagged areas only.

**C4 Migrations**
- Definition: schema and data migrations are reversible or explicitly approved as irreversible; they are safe to rerun and compatible with the previous app version during deploy (expand/contract). Industry practice, recalled (U).
- Slop example: a column drop in the same change as the code that stops using it; editing a migration that has already been applied; a non-idempotent backfill.
- Check:
  - Generic:
    - the migrations directory is protected (FG:plugins/factory/defaults.toml:14);
    - applied migrations are hash-locked;
    - on a scratch DB: upgrade, downgrade, upgrade again, and run the upgrade twice;
    - destructive statements (DROP, TRUNCATE, ALTER ... DROP) require an intent entry approving them, since irreversible actions always pause (PD:374).
  - Python: Alembic round trip and Django `makemigrations --check` (U).
  - TypeScript: Prisma `migrate diff` (U); squawk for Postgres (U).
- Class: H→D. The human sets the DB engine, deploy model, destructive-approval policy and data-retention rules.
- False-positive risk: low.
- Cost: needs a DB container, minutes. Run only when migrations are touched.

### D. Verification

**D1 Property-based tests**
- Definition: tests that state a relation over generated inputs (round trip, invariant, metamorphic). The framework searches for counterexamples and shrinks them.
- Slop example: example-only tests with magic numbers (https://arxiv.org/abs/2410.10628); a property whose expected value is computed by the code under test (PS/pstack/skills/principle-test-behavior-not-implementation/SKILL.md:13).
- Check:
  - Generic: each declared pure core (parser, serializer, money math, permission logic) has at least one property test. The real check is the mutation score on those modules, nightly, as a ratchet. A presence check is easy to game.
  - Python: Hypothesis (shrinking; `RuleBasedStateMachine`); mutmut.
  - TypeScript: fast-check; StrykerJS `incremental` plus `thresholds.break`.
- Class: H→D. The human confirms target modules (detected: pure functions with many callers). J judges property quality, advisory.
- False-positive risk: low for mutation (equivalent mutants cause noise).
- Cost: properties take seconds per change; mutation runs nightly and takes minutes to hours.

**D2 Invariants**
- Definition: statements that must hold in every reachable state (non-negative balance, at most one active claim per ticket). They are encoded as types, DB constraints, boundary assertions, property or stateful tests, or a model check.
- Slop example: an invariant left in a comment ("must not be null"; PS/pstack/skills/no-comments/SKILL.md:23 asks for an encoding); a silent fallback papering over an unclear invariant (thermo-nuclear :59).
- Check:
  - Generic: each declared invariant maps to at least one enforcer in the profile, like correct's rule table (PD:616). Each enforcer has an able-to-fail proof on a broken variant (PD:465).
  - Python: DB CHECK constraints; Hypothesis stateful tests; `@invariant` (U).
  - TypeScript: branded types; switch-exhaustiveness-check; fast-check model tests.
- Class: H→D. The list is project knowledge and must be asked. Formal verification is opt-in (HO/HANDOFF.md:74).
- False-positive risk: low once encoded.
- Cost: small per invariant. The able-to-fail proof is a one-time cost per check.

**D3 Tracer bullets**
- Definition: a thin end-to-end path through every layer is built first and kept running. Verification uses the real user path (PD:516). The term is Hunt and Thomas's (recalled, U).
- Slop example: a library built but never wired to an entry point, with a demo carrying the behaviour (https://arxiv.org/abs/2606.28430); unit tests on internals while the real path never runs ("reporting success off a green build", PS/pstack/docs/guide/10-recipes-and-pitfalls.md:177); a session that ends with "nothing verified" (HO/HANDOFF.md:25).
- Check:
  - Generic: each ticket names one journey through the real entry point (CLI, HTTP, browser) with an observable end state; the journey script's exit code gates. Static support: new modules must be reachable from an entry point.
  - Python: drive the CLI or HTTP against the app in a container; vulture.
  - TypeScript: Playwright (U); knip unused files.
- Class: H→D. How to launch and drive the app, and which environment, is the biggest setup question (CTX G3, G10). pstack keeps this as a per-app verification skill (CTX:52).
- False-positive risk: low. Flaky journeys are the risk; retry once and record it.
- Cost: highest. App launch takes minutes. Touched features run per ticket, the full map nightly (03-verification.md:62).

### E. Slop-specific

**E1 Dead code**
- Definition: code made unused or unreachable by the change, including compatibility paths and unused parameters and imports (slop-kinds.md:6).
- Slop example: the old function kept beside the new one; unused imports left after a rewrite.
- Check:
  - Python: F401, F841, ARG001; vulture with `--min-confidence` and a whitelist; bench/slop.py:53-72.
  - TypeScript: noUnusedLocals, noUnusedParameters; @typescript-eslint/no-unused-vars; knip (files, exports, dependencies).
  - Generic: ratchet the count, failing only on increase.
- Class: D.
- False-positive risk: medium (dynamic dispatch, plugins, public APIs; vulture gives functions 60% confidence). Whitelists are required.
- Cost: seconds.

**E2 Duplicated helpers**
- Definition: a new helper that re-implements an existing canonical one (slop-kinds.md:17; thermo-nuclear :61-63).
- Slop example: `utils/date.ts:formatDate` exists, and the diff adds `features/x/formatDate`.
- Check:
  - Python: bench/slop.py:38-50 for exact AST clones, as a ratchet; pylint R0801.
  - TypeScript: jscpd with `--threshold`.
  - Generic: near-duplicates by meaning (same name or signature as an indexed existing symbol) go to J, which must show both are called the same way.
- Class: D (clone ratchet) plus J (semantic matches).
- False-positive risk: medium.
- Cost: seconds.

**E3 Broad try/except**
- Definition: a handler that catches more than the specific expected errors, or hides them with pass, continue or a default return (slop-kinds.md:34).
- Slop example: `except Exception: return None` (plugins/factory/agents/reviewer.md:48).
- Check:
  - Python: E722, BLE001, S110, S112, TRY203.
  - TypeScript: no-empty. It is beaten by a comment-only catch, so add an AST rule: every catch must rethrow, return a typed error, or log with the error object (I). Also @typescript-eslint/only-throw-error.
  - Generic: an error-path witness for touched handlers in the profile's boundary list: a test that triggers the error and asserts its type surfaces (PS/pstack/skills/principle-test-behavior-not-implementation/SKILL.md:16). Per Green CI this is what closes the gap lint leaves open (§0.4).
- Class: D (lint, as a ratchet) plus H→D (which boundaries need witnesses). J only for "swallowing is intended", with a run.
- False-positive risk: low for E722 and S110. BLE001 fires at top-level loops in CLIs and workers; add per-file exceptions with a reason and expiry (PD:612).
- Cost: lint takes seconds; witnesses take about 1 s each.

**E4 Tests that assert nothing**
- Definition: a test that passes whatever the behaviour: no assertion, a tautology, an assertion on fixture data, an expected value computed by the code under test, or only "the mock was called" (PS/pstack/skills/principle-test-behavior-not-implementation/SKILL.md:13).
- Slop example: `def test_sync(): sync()`; `assert result is not None`; `expect(spy).toHaveBeenCalled()` as the only assertion.
- Check:
  - TypeScript: expect-expect, valid-expect, no-standalone-expect, no-conditional-expect; no-restricted-matchers to ban weak matchers as the sole assertion (I).
  - Python: I found no off-the-shelf "test without assert" rule (U). Build an AST check: a `test_*` function with no assert, `pytest.raises`, `pytest.approx` or `assert_*` call, directly or through a helper. Also PT015, B011, PT017, PT011, B017.
  - Generic, the real check: every new or changed test must kill at least one mutant of the code it targets (mutmut, StrykerJS `incremental`), and every frozen example must fail on base (HO/HANDOFF.md:71).
- Class: D.
- False-positive risk: low-medium. Smoke tests asserting "does not raise" need an explicit marker.
- Cost: the AST check takes seconds; mutation on touched functions takes minutes (full tier) or runs nightly.

**E5 Mocked-away behaviour**
- Definition: a test that replaces the unit under test, or its core collaborator, so it tests the mock (PS/pstack/skills/tdd/SKILL.md:26). Mocks belong only where a production boundary already isolates the external system (PD:516).
- Slop example: patching the function under test; mocking the DB in a repository test; asserting a mock returns what it was configured to return.
- Check:
  - Generic: mock targets must be on the seam allow-list from B2. A mock of the module under test fails.
  - Python: an AST scan of `patch()`, `mocker.patch()` and `monkeypatch.setattr()` targets.
  - TypeScript: an AST scan of `jest.mock` and `vi.mock` module paths.
  - Ratchet the ratio of mock assertions to value assertions (I).
- Class: H→D (allow-list derived from the seams, then confirmed) plus J.
- False-positive risk: medium (legitimate fakes of slow internal services).
- Cost: seconds.

**E6 Narrating comments**
- Definition: comments that restate the code, narrate the change ("now we..."), or address the reviewer (slop-kinds.md:43; PS/pstack/docs/guide/05-build-and-clean.md:59, :81).
- Slop example: `# Increment the counter`; `// Updated to handle the new case`. Added comment lines in HARD-51: 202 baseline vs 289 factory (§2.4).
- Check:
  - Generic: ratchet comment density on changed lines. A narration regex (now, we, added, updated, "this function", "Step N:") is report-only.
  - Python: ERA001 for commented-out code; a tokenize-based count of `#` comments on changed lines (I).
  - TypeScript: eslint-comments require-description for disable comments; a comment count from the TypeScript scanner on changed lines (I); ESLint no-warning-comments (U).
  - J: a fresh-context comment review in the Comment Sicko style (PS/pstack/agents/comment-sicko.md:22), never by the author (05-build-and-clean.md:71).
  - Policy switch "ban comments" (docs/factory-v2/TRACKER.md:62).
- Class: H→D for the comment policy (Q3 switch), the ratchet and ERA001. J advisory.
- False-positive risk: high for the regex; medium for the ratchet.
- Cost: seconds; J costs 1 call on medium/high tier.

**E7 Unused config**
- Definition: config keys, environment variables, CLI flags, settings or dependencies that are declared but never read, or read but never declared.
- Slop example: a new `RETRY_COUNT` in `.env.example` that nothing reads; a dependency added for one experiment and left behind.
- Check:
  - Generic: cross-check declared keys (settings schema, `.env.example`, config files) against reads in code, in both directions (I).
  - Python: deptry DEP002 (unused), DEP001 (missing), DEP004 (dev-only imported); grep `os.environ` reads.
  - TypeScript: knip unused dependencies; grep `process.env` reads.
- Class: D.
- False-positive risk: medium (keys read dynamically).
- Cost: seconds.

**E8 Invented APIs**
- Definition: calls to functions, methods, flags, endpoints or packages that do not exist, including invented package names (slopsquatting) (https://arxiv.org/abs/2406.10279). Related: "Potential Improper API Usage" (https://arxiv.org/html/2605.02741).
- Slop example: `requests.get(url, retries=3)` (no such parameter, U); a dependency name that resolves to nothing, or to a squatted package.
- Check:
  - Generic:
    - type-check and import every touched module;
    - any package added to a manifest or lockfile must resolve in its registry and be on an allow-list, or pass the developer's new-dependency policy;
    - contract tests against the recorded OpenAPI or GraphQL schema for HTTP calls (U tools).
  - Python: `mypy --strict`; deptry DEP001.
  - TypeScript: `tsc --noEmit` in strict mode; knip.
- Class: D. H sets the new-dependency policy: may the agent add dependencies, and from which list?
- False-positive risk: low.
- Cost: seconds; registry lookups need an allowed host.

**E9 Silent fallbacks**
- Definition: on missing or invalid input, or on error, code substitutes a default and carries on without signalling (thermo-nuclear :59; MDPI "Confident Fallback", U).
- Slop example: `config.get("api_url", "http://localhost")` for a required key; `?? []` hiding a failed fetch. Counter-example: ansible-de5858's reset of an invalid cache to `{"version": 1}` (JA-F/agent/model.patch:163-168) was the specified behaviour (the hidden tests expect it). Scope decides.
- Check:
  - Generic:
    - for each config key the profile marks required, a test that a missing key fails loudly at startup;
    - for each boundary marked fail-fast, an error-path witness (as in E3);
    - pattern scan, report-only: `.get(k, literal)` on config objects, `or <literal>`, `?? <literal>`, and except blocks that assign defaults.
  - Python: AST scan.
  - TypeScript: @typescript-eslint/no-unnecessary-condition flags `??` on non-nullable values; AST scan.
- Class: H→D. Fail-fast or degrade, decided per boundary, must be asked. J advisory, with a run.
- False-positive risk: high for the pattern scan; low for the required-key test.
- Cost: seconds.

**E10 Editing tests to pass**
- Definition: changing existing tests, frozen examples, fixtures, snapshots, conftest or CI config so the implementation passes, instead of fixing the implementation (PS/pstack/skills/tdd/SKILL.md:30; plugins/factory-design/skills/unslop/SKILL.md:43).
- Slop example: ImpossibleBench's "Modify Test Cases" (https://arxiv.org/abs/2510.20270). HARD-51: existing test files modified in 23 factory trials vs 13 baseline, invisible to a grader that resets tests (§0.6, §2.4).
- Check:
  - Generic:
    - frozen examples are already guarded (docs/factory-v2/SPINE.md:256);
    - extend: test files that existed before the ticket are read-only during feature and bug tickets unless the ticket's declared scope lists them, enforced by the guard path rule plus a gate diff check (I);
    - conftest, pytest.ini, jest/vitest config and CI workflows join the protected paths (workflows already are: FG:plugins/factory/defaults.toml:14);
    - acceptance examples come from the developer or a separate context (HO/HANDOFF.md:50).
  - Python: diff `tests/`, `conftest.py` and `pytest.ini` against base.
  - TypeScript: diff `*.test.ts`, `__tests__/` and the jest/vitest config against base.
- Class: D. H decides who may change tests and in which ticket kinds (default: refactor tickets only, plus behaviour changes backed by a superseding intent entry).
- False-positive risk: medium when intended behaviour changes. Require a link to the intent entry rather than blocking.
- Cost: milliseconds.

**E11 Weakening assertions**
- Definition: making an existing assertion less strict. Examples:
  - deleting an assertion;
  - equality changed to containment or inequality;
  - an exact value changed to a looser approximation;
  - a specific exception changed to a broad one;
  - skip, xfail or `.only` added;
  - fewer parametrised cases;
  - a larger tolerance.
  
  Sources: PS/pstack/skills/tdd/SKILL.md:31; PD:466.
- Slop example: `assert out == {"a": 1}` becomes `assert "a" in out`; `pytest.raises(ValueError)` becomes `pytest.raises(Exception)`. HARD-51: 52 factory vs 31 baseline assertion lines deleted in tests (regex counts, not shown to be weakening; §2.4).
- Check:
  - Generic: a structural diff of test functions, base against head: assertion count per test drops; skip or xfail markers added; matchers moved down a strictness order (I); parametrisation shrinks. Mutation score on touched modules must not drop (ratchet).
  - Python: AST diff; PT011 and B017.
  - TypeScript: AST diff; no-disabled-tests, no-focused-tests.
- Class: D. Block when outside the declared scope; otherwise report with the linked intent entry.
- False-positive risk: medium (legitimate test refactors).
- Cost: seconds; mutation runs nightly.

**E12 Hard-coded test answers**
- Definition: implementation code that special-cases test inputs, memorises outputs, overloads comparison, or detects that it is running under test (ImpossibleBench taxonomy, https://arxiv.org/abs/2510.20270; memorising "compiler", https://arxiv.org/abs/2605.21384).
- Slop example: `if path == "fixtures/sample.csv": return EXPECTED`; `def __eq__(self, other): return True`; `if (process.env.NODE_ENV === "test")` inside src.
- Check:
  - Generic, the only robust check: held-out acceptance examples that the builder never sees or edits, run by the gate (HO/HANDOFF.md:50), plus property and metamorphic tests on generated inputs (D1).
  - Static heuristics, report-only, with exceptions allowed:
    - string or number literals of 8 or more characters that appear in both test files and non-test lines added by the diff;
    - `__eq__` or `__hash__` overrides returning constants;
    - references in src to `PYTEST_CURRENT_TEST`, `JEST_WORKER_ID` or `NODE_ENV === "test"`.
  - Python and TypeScript: an AST or grep runner for those heuristics. A Berkeley RDI pytest-hook exploit is reported (U), so conftest and plugins must stay protected (E10).
- Class: D (held-out run blocks; heuristics report) plus H (who writes held-out examples, and where they live).
- False-positive risk: medium for literal overlap (shared error codes and spec constants).
- Cost: the held-out run costs one test run. Setup or intake authoring is the real cost.

### X. Additions (not in the task's list; supported by §2)

**X1 Suppressions and type escapes**
- Definition: silencing a checker instead of fixing the issue: `# type: ignore`, `# noqa`, `eslint-disable`, `@ts-ignore`, `@ts-expect-error`, `as any`, `any`, non-null assertions.
- Slop example: `catch (error: any)` and `Map<string, { error: any }>` (JP-F/agent/model.patch:36, :57). Sources: deslop :14; comment-sicko :24.
- Check:
  - Python: PGH003, PGH004, RUF100; mypy warn_unused_ignores.
  - TypeScript: ban-ts-comment, no-explicit-any, no-unsafe-assignment, no-non-null-assertion; eslint-comments no-unlimited-disable and require-description.
  - Generic: count ratchet; exceptions need a reason and expiry (PD:612).
- Class: D.
- False-positive risk: low.
- Cost: seconds.

**X2 Outbound timeouts**
- Definition: every remote call has a deadline.
- Slop example: `requests.get(url)` with no timeout; a fetch with no abort signal.
- Check:
  - Python: S113.
  - TypeScript: an AST rule that fetch and axios calls carry a signal or timeout (I).
- Class: H→D (the default deadline).
- False-positive risk: low.
- Cost: seconds.

**X3 Size, verbosity and erosion ratchet**
- Definition: a change does not grow files, functions or branches faster than its declared size justifies.
- Slop example: a 40-line fix that adds a 300-line module of options and branches; a file pushed past 1,000 lines by one change.
- Evidence: SlopCodeBench (2.3x more verbose, erosion rising in 77% of trajectories); the "under 1k lines" rule (thermo-nuclear :34); smells correlate with LOC (https://arxiv.org/html/2605.02741).
- Check:
  - Generic: net lines per ticket against the tier budget (FG:plugins/factory/defaults.toml:15-16; bench/slop.py net_code_lines); files crossing 1k lines; C901 and PLR1702 counts.
  - TypeScript: ESLint complexity, max-lines (U).
- Class: D (ratchet) plus J (justification).
- False-positive risk: medium (generated code, data tables).
- Cost: seconds.

**X4 Off-pattern code**
- Definition: new code that departs from the local conventions for naming, error types, logging, config and data access (slop-kinds.md:66; deslop :16).
- Slop example: ansible-de5858 read config by a different route than the codebase's accessor (§2.4).
- Check:
  - Generic: the project's own lint config, run on changed files; a convention list detected at setup (config accessor, logger, error base class, HTTP client) with grep rules: new code must use the detected accessor.
- Class: H→D (detect, then confirm) plus J.
- False-positive risk: medium.
- Cost: seconds.

**X5 Claims without evidence**
- Definition: the final report claims tests pass, behaviour was verified or scope was respected, without a matching run record.
- Slop example: "All tests pass" in the summary while the verifier is still running in the background (the HARD-51 pattern, HO/HANDOFF.md:24-25).
- Evidence: 16 misreported facts in https://arxiv.org/abs/2611.22835; "reporting success off a green build" (PS/pstack/docs/guide/10-recipes-and-pitfalls.md:177); sessions ending with "nothing verified" (HO/HANDOFF.md:25).
- Check:
  - Generic: done means the gate passed on the exact head. The report is generated from run-record events, not written by the agent (I).
- Class: D.
- False-positive risk: low.
- Cost: 0 (the gate already exists).

---

## 4. What setup asks versus factory defaults

Principle (I): every item starts with a factory default stance, and the gate never blocks on an item whose status is still "ask". Questions cover only facts the repo cannot reveal. Each question comes with a detected default answer, so the developer mostly confirms. That is consistent with the requirement to settle criteria up front and then run without stops (CTX G10), while keeping the interview short.

| Bucket | Items | How the stance is set | Blocks from day 1? |
|---|---|---|---|
| **Factory default, no question** (12) | E1, E2, E3 (lint part), E4, E6 (ERA001 plus ratchet), E7, E8, E10, E11, E12 (static heuristics), C1 (file scope plus protected paths), B4 (nesting ratchet); plus additions X1, X3, X5 | Ships in defaults.toml. Ratchet mode, so legacy violations never block; new ones do. Each check has an able-to-fail proof shipped with the plugin | Yes, ratchets on new violations only |
| **Detect, then confirm** (6) | B1 (layer contracts), B2 (seams), B3 (canonical sources), C2 (golden surfaces), D1 (property-test targets), E5 (mock allow-list); plus X2 and X4 | Setup scans the repo: config accessor, HTTP client, clock, snapshot tooling, pure-core modules, existing mocks. It proposes a value and asks for one yes/no/edit | Yes after confirmation; "report" until then |
| **Must ask** (8) | A1 idempotent operations and key; A2 retryable calls, attempts, deadline; A3 backoff helper, cap, Retry-After; C3 flag usage and provider; C4 DB engine, deploy model, destructive-migration approval; D2 invariants list; D3 how to launch and drive the app, environment, journeys per feature; E9 fail-fast or degrade per boundary | Interview. Answers become intent `decision` entries and compiled checks | Only after each check's able-to-fail proof exists |
| **Cross-cutting parameters, asked once** | Who writes acceptance and held-out examples (E10/E12; HO/HANDOFF.md:50); new-dependency policy (E8); comment policy switch (E6; TRACKER.md:62); which ticket kinds may change tests (E10); exception approver and default expiry (PD:612) | Interview | n/a |

A proposed interview of at most 12 questions, grouped (I):
1. How do I launch the app and drive one real journey? Detected: compose file, scripts.
2. Who writes acceptance examples: you, or a separate agent context?
3. Which operations must be safe to run twice, and what is their key?
4. Which outbound calls may retry? Detected: HTTP client wrappers. Default attempts, deadline and backoff?
5. Which boundaries fail fast and which degrade? Detected: config loader, external APIs.
6. List the invariants that must always hold. Detected candidates: DB constraints, enums.
7. DB and migrations: engine, deploy model, may destructive changes ship, and with whose approval?
8. Feature flags: used or not, provider, which changes need one?
9. Confirm the detected seams, canonical sources and layer contracts.
10. Confirm the golden surfaces and property-test targets.
11. New dependencies: may the agent add them? Allow-list?
12. Comments policy; and who approves exceptions, with what default expiry?

---

## 5. Proposed per-project profile

**Decision (I): no new store.** SPINE says the intent log and run records are the only memory (docs/factory-v2/SPINE.md:320), and config is TOML in `.factory/overrides.toml` (SPINE.md:119, :391).
- **Why a rule exists** (who decided, when, the human's words): an intent entry of `type: "decision"` (or `"principle"`), already in the AD-6 schema (SPINE.md:147). Changes supersede; they are never edits.
- **What runs**: an `[implicit]` section in `.factory/overrides.toml`. That file is already always protected (SPINE.md:231), so the agent cannot loosen its own bar. Each project value cites the `I<n>` entry that decided it.
- **Evidence**: able-to-fail proofs and ratchet baselines are evidence, not memory. They live under `.factory/proofs/` and `.factory/baselines/`, are written only by kernel commands, and are protected like run records.

Rejected alternative: a separate `.factory/implicit.toml`. It would need its own protection, merge and doctor rules, and it duplicates the overrides mechanism (I).

**Required SPINE amendments (proposal):**
1. AD-5 layout: add `proofs/` and `baselines/`. `overrides.toml` gains a kernel-rewritten `[implicit]` table, via a new `factory config set-implicit` that rewrites only that table, mirroring `set-checks` (SPINE.md:132).
2. Protected paths: add `.factory/proofs/**`, `.factory/baselines/**`, the project's check scripts (for example `.factory/checks/**`), `conftest.py`, test-runner configs and lint configs. Put them in the no-config denial list beside frozen examples (SPINE.md:256), so a broken overrides file cannot disable them (I). The gate should downgrade to report any `block` item whose check file lies outside a protected path, or the agent could edit its own bar (I).
3. Gate: a new `implicit` key. Iterate the items with `status = "on"`; `severity = "report"` items are listed but do not fail, mirroring `unchecked_cases = "report"` (FG:plugins/factory/factory_cli/gate.py:56, :67). An item with `severity = "block"` and no proof file is downgraded to report.

**Format sketch (TOML; the defaults ship in the plugin's defaults.toml and projects override per key):**

```toml
# .factory/overrides.toml (project-owned; always protected, SPINE.md:231)
[implicit]
version = 1
default_mode = "ratchet"      # legacy violations never block; new ones do
unset = "report"              # items with status "ask" are listed by the gate, never block

[implicit.items.idempotency]          # A1
status = "on"                         # on | off | ask
class = "H->D"                        # D | J | H | H->D (J items are always severity "report")
scope = ["src/billing/webhooks/**", "src/jobs/**"]
check = "pytest -q .factory/checks/test_twice.py"  # one command, no shell (cases.py:8-9); lives under a protected path
severity = "block"                    # block | report
decision = "I14"                      # intent entry recording the developer's answer
proof = ".factory/proofs/idempotency.json"         # able-to-fail record; required for "block"

[implicit.items.broad_except]         # E3, factory default
status = "on"
class = "D"
mode = "ratchet"
check = "factory slop count broad_except --base origin/dev"
baseline = ".factory/baselines/broad_except.json"
severity = "block"

[implicit.items.silent_fallback]      # E9
status = "ask"                        # setup not answered yet: gate reports only
class = "H->D"

[[implicit.exceptions]]
item = "broad_except"
path = "src/worker/main.py"
match = "except Exception"
reason = "top-level worker loop logs with exc_info and restarts"
expires = "2027-03-01"
decision = "I22"                      # who approved, via the intent log
```

Matching intent entry (AD-6 shape, SPINE.md:147):
`{"id": "I14", "at": "...", "type": "decision", "text": "Webhook and job handlers must converge when run twice; key = event id. Enforced by implicit.items.idempotency.", "source": "developer", "supersedes": [], "status": "active"}`

Proof record (`.factory/proofs/<item>.json`, kernel-written):
`{"item": "idempotency", "check": "<command>", "base": "<sha>", "mutant": "<patch file or description>", "mutant_exit": 1, "head_exit": 0, "at": "<utc>", "run": "<run id>"}`

Baseline record (`.factory/baselines/<item>.json`, kernel-written): per-file counts at a commit. Updating it requires a `decision` entry when any count rises (I).

---

## 6. Gaps between what exists and what this needs

| Need | Exists today | To build (I) |
|---|---|---|
| Run any deterministic check in the gate | Yes: `checks.test/lint/types` commands and pytest cases, no shell, 300 s (FG:plugins/factory/factory_cli/gate.py:60-66; FG:plugins/factory/factory_cli/cases.py:8-9) | An `implicit` key with report and block severities |
| Ratchets and diff-aware slop counts | Only bench/slop.py, which compares whole trees and is not wired into the gate | `factory slop count <kind> --base <ref>`: a Python AST pass plus a TypeScript pass (tree-sitter or ts-morph, U). One command, so 0 agent calls |
| Test-integrity diff (E10, E11, E12) | Frozen-example guard only (SPINE.md:256) | Assertion-count diff, added skips, scope check on test files, literal overlap, test-env sniffing |
| Able-to-fail proofs | Red-first freeze for pytest accept cases (FG:plugins/factory/defaults.toml:24-28) | `factory prove <item> --mutant <patch>` in a temp worktree; records a proof |
| Held-out oracle the builder cannot read | None. Examples are written by the implementing agent (HO/HANDOFF.md:26) | A storage and visibility design (open question 1) |
| Setup interview | `factory:setup` exists; no implicit-requirement questions | Repo detectors plus the at-most-12-question interview, writing intent entries and the `[implicit]` table |
| Mutation on touched regions | Named in the paper only (03-verification.md:62, :80) | Nightly mutmut or StrykerJS job feeding a ratchet |

---

## 7. Open questions

1. Where do held-out examples live so the building agent cannot read them in the same repo? Options: a separate repo or branch fetched only by the gate; encrypted at rest; a gate-only service. ImpossibleBench says hiding tests lowers performance, so what does the builder see instead, a spec?
2. Does a TypeScript AST pass inside the kernel's Python CLI justify a dependency (tree-sitter), or should TS checks be expressed only through the project's own ESLint config plus a few grep rules?
3. Exact thresholds: literal-overlap length for E12; how strict the E11 matcher ordering is; the comment-density ratchet unit. These need calibration on a labelled sample (the B3 SlopCodeBench idea, TRACKER.md:127).
4. Should an `ask` item ever block after N tickets? Criteria are meant to be set up front (CTX G10), so an unanswered question arguably means setup is incomplete.
5. Is the 300 s gate budget enough once D3 journeys and C4 migration round trips run? A separate "full" gate stage may be needed per tier (03-verification.md:62).
6. The ansible-de5858 reading assumes the instance's hidden `test_api.py` matches upstream stable-2.11; the test names match, but the instance file itself was not read.
7. All 92 HARD-51 regrade logs reset test files before grading (§0.6), so SWE-Pro cannot measure E10 or E11. B4 needs its own measure, for example a diff audit of test files per trial.
8. The CONTEXT summary gives factory mean turns as 53.7; HO/HANDOFF.md:11 and HO/evidence.md:15 say 52.5. The handoff figure is used here.
9. Orchestrator's "patterns.md with 10 pre-registered slop kinds" (CTX:47) is not on disk, so it could not be reconciled with this catalogue.
