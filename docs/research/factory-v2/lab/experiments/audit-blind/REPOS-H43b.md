# H43b real repos (recorded 2026-12-13, before any run)

| role | repo | URL | commit | commit date | licence | tracked text lines | py/js/ts lines |
|---|---|---|---|---|---|---|---|
| Python | requests | https://github.com/psf/requests | 76dfda3dbbe33933fa68700320ad889a3b97aa6a | 2026-12-03 | Apache-2.0 | 27,852 | 12,032 |
| JS | express | https://github.com/expressjs/express | 43fca52d28a422c8be48fd489cbd4f2d6152bab6 | 2026-11-02 | MIT | 27,332 | 22,046 |
| mixed (Python + JS + CSS + Django HTML templates + reST docs) | ddt (django-debug-toolbar) | https://github.com/django-commons/django-debug-toolbar | c1d8e5d9cf9acdf4180d3494beb9bd6724c6c1ab | 2026-12-12 | BSD-3-Clause | 24,832 | 14,474 (13,122 py + 1,352 js) |

Line counts exclude images, fonts, lock files, .min.js/.min.css, .map, .po/.pot and cert material. Clones are --depth 1 at the commit above, in repos/<name>. Only `git archive HEAD` (tracked files) enters a container.

Prompts: frozen files from sf-lab-losses .../audit-blind/model/prompts, sha256 verified identical to PROMPTS.md (comments a78ca299..., docs cedce4cc..., deadcode b96efd3d...).


Replaced before any run: mkdocs (2862536...) was cloned first and dropped because it measured 43.8k lines, outside 3k-30k.

## Run protocol (pre-registered)

- Runner: run_one.sh copied from audit-model, changed only in paths, the prompt directory (the hash-checked frozen dir) and container names (audit-real-<repo>-<kind>-a<attempt>). Same image, model, flags, --max-turns 80, --max-budget-usd 1.50, 900 s timeout. Parallelism <= 3.
- Pilot first: requests/comments. Read total_cost_usd, num_turns, subtype before launching the rest.
- Failure = is_error, subtype not success, exit 124 (timeout), or no parseable array. A failure from budget, max turns or timeout is not retried with the same prompt; it goes straight to chunking. Other failures are retried once.
- Chunking (only if needed): the whole repo stays in the container (so cross-directory references are visible). The frozen prompt gets one appended line: "Report findings only for files under <dir>/ (for the root chunk: files at the repository root). You may read any file to check a candidate." Its text and hash are recorded in RESULTS.md as a deviation.
- Stop rule: stop launching audit runs once the ledger reaches $8; reserve the rest of the $12 for verification.

## Scoring protocol (pre-registered)

- Conversion as in audit-model PROMPTS.md: confidence "doubt" items are kept separately and not scored; everything else is a finding.
- Sample: all findings if <= 40 per kind pooled over repos, else 40 sampled (random seed 43) proportionally per repo.
- Judge 1 (my own check): I read the cited line and its context and grep for references before reading Judge 2's verdict. Labels true / false / unclear with a reason, written to labels-own.json before verifier outputs are opened.
- Judge 2 (verifier container): frozen prompt verify.txt (hash in VERIFY.sha256), one run per repo-kind, whole repo present, findings passed as JSON, same image/flags, --max-budget-usd 1.00. Each finding gets true / false / unclear.
- Rules judged as written in the frozen prompt, including its "never findings" list. Findings in vendored third-party files are judged the same way (the prompt does not exclude them) but flagged.
- Final label: true only when both judges say true. Precision reported (a) strict: unclear counts as false; (b) lenient: unclear excluded. Also per-judge precision and agreement. Bar: strict precision >= 0.8 per kind. n is shown with every precision; a kind with n < 10 is reported as underpowered.
