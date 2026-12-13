# H43: model-read audit vs kernel pattern rules (held-out seed set)

Model: claude-sonnet-5-5 (confirmed from modelUsage in every run JSON), Claude Code 2.1.332 headless in localhost/factory-bench:dev.
Prompts frozen before any run: /private/tmp/claude-501/s/920867281542/scratchpad/audit-model/PROMPTS.md (sha256 of each prompt file inside; PROMPTS.md itself 48ba7598...9328).
Outputs hashed before scoring: /private/tmp/claude-501/s/920867281542/scratchpad/audit-model/OUTPUTS.sha256. Raw JSON: /private/tmp/claude-501/s/920867281542/scratchpad/audit-blind2/raw/model-s{1,2}/. Full scorer reports: /private/tmp/claude-501/s/920867281542/scratchpad/audit-blind2/RESULTS-model-s1.md and RESULTS-model-s2.md.
Scorer: audit-blind2/score.py with one additive `--raw` flag (reads raw/<tag>/ instead of running factory; match rules, TOL=2 and BAR=0.8 untouched; original kept at /private/tmp/claude-501/s/920867281542/scratchpad/audit-model/score.py.orig).
Seeds 1 and 2 = two independent runs of the same frozen prompt (sampling variance).

## Results (all repos pooled, 6 repos)

| kind | seed | recall (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) | findings emitted | unmatched findings | bar 0.8 |
|---|---|---|---|---|---|---|---|---|
| comments | s1 | 36/37 = 0.97 | 0.97 | 1/42 = 0.02 | 0/42 = 0.00 | 36 | 0 | PASS |
| comments | s2 | 36/37 = 0.97 | 0.97 | 1/42 = 0.02 | 0/42 = 0.00 | 36 | 0 | PASS |
| docs | s1 | 43/43 = 1.00 | 1.00 | 41/47 = 0.87 | 2/47 = 0.04 | 46 | 1 | PASS |
| docs | s2 | 43/43 = 1.00 | 1.00 | 40/47 = 0.85 | 0/47 = 0.00 | 44 | 1 | PASS |
| deadcode (secondary) | s1 | 22/22 = 1.00 | 1.00 | 0/29 = 0.00 | 0/29 = 0.00 | 23 | 1 | PASS |
| deadcode (secondary) | s2 | 21/22 = 0.95 | 0.95 | 0/29 = 0.00 | 0/29 = 0.00 | 22 | 1 | PASS |

Kernel baseline (held-out, from the task brief): comments 0.57, docs 0.63.

Reading the docs look-alike column: the +-2 rate (0.85-0.87) is an artefact of the docs seeds putting look-alikes on lines adjacent to defects, so a correct finding on the defect line also lands within +-2 of the look-alike. With each candidate credited only to its nearest label, the docs look-alike rate is 2/47 (s1) and 0/47 (s2). Total docs findings (46/44) barely exceed the 43 defects, which agrees with the nearest reading. The two s1 nearest look-alike hits: habit-board README.md:16 (a key that exists, flagged removed_symbol among three adjacent lines) and retrykit README.md:9 (wrong_fact on a line whose strategy/cap exist).

Misses: comments, both seeds: mdlinkcheck src/check.js:43 (a comment restating a ternary). Deadcode s2: notify-svc src/lib/legacyQueue.js:1 (an unused module); the model flagged the class at line 4 instead, 3 lines away, outside +-2. That is a line-placement miss, not a detection miss.

## Cost and time

| kind | runs | cost (USD) | sum of run wall time |
|---|---|---|---|
| comments | 12 | 0.47 | 107 s |
| docs | 12 | 0.45 | 126 s |
| deadcode | 12 | 0.53 | 109 s |
| **total** | 36 | **1.45** | 342 s (about 1.6 min elapsed at 4 in parallel) |

About $0.04 and 9 s per repo per kind; 7-18 turns per run. No failed runs and no retries; every run returned is_error=false, subtype=success and a parseable array. Every container (audit-model-*) was started with --rm and removed in a trap; `docker ps -a --filter name=audit-model-` is empty.

## Verdict

H43 holds on this set: for both seeds, comments recall is 0.97 (kernel 0.57) and docs recall is 1.00 (kernel 0.63), both above the 0.8 bar. On nearest attribution the look-alike flag rate is 0.00 to 0.04. Both seeds agree to within one finding per kind. Deadcode (secondary arm) also passes at 1.00 and 0.95, with no look-alikes flagged.

Limits:
- The repos are small (each run took 7-18 turns), so "read every file" is cheap here. On month-scale repos, cost and coverage are untested and the reading has to be chunked.
- Two seeds is a small sample.
- The prompts add two rules beyond kinds.md, stale_comment and wrong_fact. I wrote them without seeing the labels, but some defects may only be reachable through them.
- The scorer matches on file and line only, not on rule. A correct line with a wrong rule name still counts.
