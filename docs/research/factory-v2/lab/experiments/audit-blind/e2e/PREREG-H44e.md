# H44e preregistration: audit e2e on 89a424a with fresh held-out repos

This was written before any H44e audit run. The labels were sealed (hashes below) before this file was written.

This is the **second attempt on deadcode recall**. H44d missed deadcode at 18/22 = 0.82. The deadcode fix (f9acea7,
"flag Python modules nothing imports") was written by people who knew the H44d misses (retrykit `compat.py`, stockctl
`legacy_csv.py`). So the old held-out set is no longer held out for deadcode, and the primary bars are measured on four
new repos.

## What is tested

- **Snapshot:** git archive of exp/dynamic-setup 89a424a3b9f956043cb340a868966cdbec774162. Since 1bf7dd7 it adds:
  - f9acea7: Python modules nothing imports become `unreferenced_module` candidates.
  - 192e249: with more than one chunk, the final save refuses a single draft; every chunk must be stored with
    `--chunk N`.
  - 89a424a: `factory audit wait <kind>` blocks until every chunk is stored, and SKILL.md forbids waiting with
    `sleep`, Monitor or a shell loop.
- **Harness:** the same as the H44d follow-up (`run_h44e.sh`, sha256 4b4b45f3…).
  - Docker image localhost/factory-bench:dev, model claude-sonnet-5-5. Subagents are forced to the same model.
  - The settings file `factory setup` writes, permission mode dontAsk, and `--allowedTools Read Glob Grep Skill` only.
  - `CLAUDE_CODE_PRINT_BG_WAIT_CEILING_MS=0`, `BASH_DEFAULT_TIMEOUT_MS=BASH_MAX_TIMEOUT_MS=2400000` and an outer timeout of
    2400 s.
  - Prompt: "Run factory:audit for <kind> and save the report."
- **Driver:** `driver_h44e.py` (sha256 af6124e9…) runs at most 4 at once. It launches a run only if total spend plus the
  caps of running runs plus its own cap stays at or under $29. That total includes the medium-repo author runs. $1 is held
  for the precision verifier.

## The new held-out set

- **Repos:** four new Python repos, in audit-blind3/repos.
  - Small: csvsummary (49 KB of Python) and envguard (34 KB).
  - Medium: ledgerlite (335 KB) and tilecache (326 KB).
- **Who wrote them:** each was written by a fresh author agent. The author got only the comments, docs and deadcode
  sections of 89a424a's `references/kinds.md` and the prompt in `author-prompt-template.txt` (sha256 3e7c4120…). It did
  not get the factory source, the old blind repos or any H44 result.
  - The two medium repos were written by headless claude-sonnet-5-5 in their own containers (`author_h44e.sh`), which see
    nothing of the host. They cost $3.16 and $2.98, counted in the $30 cap.
  - The two small repos were written by general-purpose subagents of this session, told not to read outside their output
    folder. They are not metered in dollars.
- **What was planted:** each repo has labelled defects and look-alikes for comments, docs and deadcode, with at least one
  whole unused module and one unused function or method per repo. The medium repos have at least two unused modules each.
  - Every label's `match` text sits on its labelled line (`checklabels_h44e.py`: 0 bad).
  - Defects / look-alikes per repo, comments, docs, deadcode:
    - csvsummary: 7/7, 8/6, 5/5.
    - envguard: 6/7, 8/5, 4/5.
    - ledgerlite: 16/10, 11/6, 10/7.
    - tilecache: 21/8, 9/6, 6/6.
  - Unused modules: csvsummary 1, envguard 1, ledgerlite 3, tilecache 3.
- **Sealed:** `audit-blind3/FROZEN.txt` (sha256 3b84f845…) holds:
  - Label sha256s: csvsummary 31cd9d14…, envguard 545c4661…, ledgerlite e8a07115…, tilecache 5b5598b2….
  - Repo HEADs: csvsummary 41a2516, envguard 808214b, ledgerlite c2593a1, tilecache 0da3b98.
  - `score.py` (sha256 f53967ff…, a copy of audit-blind2's) checks FROZEN.txt before it scores.
- **Kernel chunk counts:** measured with the 89a424a kernel (setup, collect, next on a temp copy, `chunkcount_h44e.sh`).
  Every fresh repo has 2 chunks for comments and 2 for docs, so all 8 comments and docs runs on the fresh repos have more
  than one chunk. Deadcode is a judge kind with no chunks. uvicorn comments has 13 chunks and pino comments has 12.

## Runs

- **Primary:** the 4 fresh repos × comments, docs and deadcode, 1 run each, 12 runs. Caps: $5 for medium comments, $2 for
  the rest.
- **Regression:** pino and uvicorn comments, seed 1, $5 cap each.
- **Secondary:** the 6 old blind repos, deadcode once each, $2 cap each. They are labelled **contaminated** and have no bar.

The order is primary, then regression, then secondary. Runs skipped by the budget rule leave their denominators and are
listed. A run that ends because of a harness cap or a container failure gets one rerun if the budget allows; it is
reported as a harness failure, not a skill failure.

## Bars (fixed before running)

1. **Fan-out: 100%** of the primary runs whose kernel chunk count is more than 1 (the 8 comments and docs runs).
   - A run passes when the main agent calls Agent and every chunk is stored by a subagent's
     `audit save <kind> --chunk N`.
   - Also reported: subagent denials and chunk saves made by the main agent.
2. **Saves complete: 100%** of the primary runs. The final save writes `.factory/audit/<kind>.json` with `complete: true`.
3. **Recall on the fresh repos: at least 0.85 for each of comments, docs and deadcode.**
   - Pooled over the 4 repos with `audit-blind3/score.py --raw`, tag `e2e-h44e`. Raw files are made from each saved
     report's non-doubt findings; doubt findings are reported separately.
   - A defect is caught when a finding in the same file is within 2 lines.
   - Findings in files that `factory setup` wrote are excluded, as before.
   - Also reported: look-alikes flagged, and the nearest-label count.
4. **Comments precision on the fresh repos: at least 0.90, strict.**
   - The pool is the non-doubt findings of the 4 fresh comments runs.
   - A finding is true when it matches a defect label (nearest label in the same file within 2 lines). It is false when its
     nearest label is a look-alike.
   - A finding that matches no label is labelled by me, with the labels hashed before any verifier output is read. It is
     also judged by the read-only verifier used in H44d. It is true only when both say true; unclear counts as false.
   - If the unmatched findings number more than 40, 40 are drawn with random.Random(43), stratified by repo, and the
     unmatched share is weighted by stratum size.
5. **Waiting: 0 waits by `sleep`, Monitor or a shell loop** across the 12 primary runs, main agent and subagents, counting
   every attempt, denied or not. And `factory audit wait` is used by the main agent in every primary run with more than
   one chunk.
   - The counts are reported. ScheduleWakeup and TaskStop are counted separately, with no bar.
6. **Regression:** pino and uvicorn comments each read every in-scope file and save complete.

**Also reported, with no bar:** rejected and unjudged counts, Edit attempts, every denial, non-factory Bash, cost and wall
time, and the deadcode recall on the contaminated old set (scored with `audit-blind2/score.py --raw`, tag
`e2e-h44e-contam`, deadcode row only).
