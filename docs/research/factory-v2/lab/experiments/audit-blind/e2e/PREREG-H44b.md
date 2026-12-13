# H44b pre-registration addendum: rerun of H44 on the commit with fixes 1-5

Written 2026-12-13 before any H44b run. Everything not listed here is unchanged from PREREG-H44.md: the bars, the
held-out set, the 4 real repos, the coverage denominator, the sample and verifier protocol, one seed, image, model.

## What changed

1. **Skill under test:** exp/dynamic-setup at 41ca99f35d41d667dee0f9a9f5a41ce16a46e2f1 (fixes 1-5; on origin). The runner
   installs from `audit-e2e/factory-41ca99f`, a `git archive` of that commit (475 files), never the live worktree.
2. **Permission profile: shipped only.** `--permission-mode dontAsk`, `--allowedTools Read Write Glob Grep Skill
   "Bash(factory *)"`, plus the allow list `factory setup` writes to `.claude/settings.json` (saved per run). No open
   Bash, no `--add-dir`, no Edit, no Agent. Skill is included so the prompt can load factory:audit. Every denied tool
   call is counted and listed per run.
3. **Two known effects, reported separately:**
   a. A ticketless-TODO, bare or code-only suppression drop now needs a quoted reason; a drop that fails stays a finding
      with `drop_refused`. Comments precision (bar 2b) is reported with and without `drop_refused` findings in the
      pool. The bar is judged on the sample drawn from all non-doubt findings (as in H44); a second sample is drawn the
      same way (Random(43), 40, proportional) from the pool without `drop_refused` findings, and labelled under the same protocol.
      Blind scoring counts `drop_refused` findings like any finding.
   b. A hybrid `covered` entry now proves the file's line count and last non-empty line were seen. It shows the end of
      the file was opened, not that the whole file was read. Claimed coverage is reported as "end opened", not as read.

## Protocol details

- FROZEN.txt re-verified before any run: all 6 label hashes and repo HEADs match, repos clean. Real repo HEADs: requests
  76dfda3, uvicorn e6a0bee, marshmallow 6467453, pino 8faeddc, all clean. Denominator sha256 58ab67d2... unchanged.
- Runner `audit-e2e/run_h44b.sh` (sha256 8709ed01835f57efc10910d522873814eb9b354368f480b951c1e558f2ceaa75), driver
  `driver_h44b.py` (sha256 d859e395ca5db434ffc7b6c966a1b70c31e0ec32fc233f692df22c699d278bdc). Containers
  `audit-e2e-h44b-*`, `--rm`, removed on exit, at most 4 at once. Outputs in `audit-e2e/runs-h44b/`, hashed before
  labels are opened. Blind scoring tag `e2e-h44b`.
- Caps: $1.50 per blind run, $4.00 per real run, $1.00 per verifier. Stop launching at $20 spent on H44b; cap $25.
- No smoke phase: the 22 cells run once. A run that fails before the claude call for an infrastructure reason is rerun once
  and reported. No amendment to the permission profile: a run that is denied and does not save is a bar-3 failure.
