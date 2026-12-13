# H45 results: measuring the verification core

Pre-registration: [PREREG-H45.md](PREREG-H45.md), commit e647895e1c1632faae98711f7bb0f0f426f2b5e8,
sha256 386c6b65ce74c70fef2991e0b020e48c22f08077c59eb7bf24951f0565c5c8c0, committed before any H45
container ran. Code under test: software-factory-v2 exp/verify-core at 839823a, as a `git archive`
snapshot. No model calls; the claude, codex and cursor-agent CLIs were never run. Cost: $0.

| part | bar | result | verdict |
|---|---|---|---|
| H45a Python | >= 80% of runnable test commands seen failing | 0 of 3 (0%) | fails, as predicted |
| H45a time | median prove <= 10 min over 12 repos | 7.45 s | holds, as predicted |
| H45b | Delta >= 0.15, CI lower end > 0 | partial corpus: Delta = -0.094, cluster CI [-0.258, +0.011] | **incomplete**; not met on the partial corpus |
| H45c | 20/20 match (B1-B3 = known gap) | 20/20 | holds, as predicted |

H45b stopped early. At 13:14 PST on 2026-12-13 the host disk filled up (about 200 MB free of
460 GB). Docker's containerd then failed every metadata write with "input/output error". 18 of
the 43 original scenarios (all of teleport, openlibrary and navidrome) never ran, and the corpus
is 20 right and 19 wrong, short of the pre-registered 30 and 30. The H45b numbers below are
interim and do not decide the bar.

## H45a: planted-break proof on real repositories

One `--rm` container per repo (localhost/factory-bench:dev; Rust in rust:1-slim-bookworm, see
deviations). The run was `factory setup`, then `factory profile prove` with the default
candidates and the default 300 s timeout. "Runnable" means a test command whose untouched status
is `proven`. "Seen" means `break.seen_failing`. "Tried" is the sum of `break.tried`.

| repo | lang | commands found | runnable test cmds | seen failing | mutants tried | prove s |
|---|---|---|---|---|---|---|
| requests | Py | 3 (pytest, ruff, make test) | 1 | 0 | 6 | 550.1 |
| marshmallow | Py | 2 | 1 | 0 | 6 | 8.0 |
| uvicorn | Py | 2 | 0 (pytest unproven) | - | 0 | 0.5 |
| django-debug-toolbar | Py | 4 | 0 (pytest broken; others exit 127) | - | 0 | 1.6 |
| django-htmx | Py | 2 | 1 | 0 | 6 | 4.7 |
| express | JS | 3 | 1 (test-ci; npm test wrongly broken) | 1 | 3 | 310.2 |
| commander | JS | 1 | 1 (red base) | 0 | 6 | 9.3 |
| pino | JS | 4 | 1 (test:smoke) | 0 | 6 | 28.5 |
| google/uuid | Go | 2 | 2 | 2 | 4 | 6.9 |
| spf13/pflag | Go | 2 | 1 (-race needs cgo) | 1 | 1 | 5.7 |
| semver | Rust | 2 | 1 | 1 | 6 | 9.8 |
| log | Rust | 3 | 1 | 1 | 1 | 4.4 |

Pooled: Python 0/3, JS 1/3, Go 3/3, Rust 2/2; all 6/11. The prediction that JS, Go and Rust
commands are "mostly seen failing" holds for Go and Rust and misses for JS (1/3). Lint commands (ruff, eslint, clippy)
are `proven` but never seen failing, by design (they need --break). Median prove time is 7.45 s;
the slowest are requests (550 s: 6 mutants over a network-heavy suite) and express (310 s).

Instrument check (Python, fresh worktree of HEAD): requests, marshmallow and django-htmx import
from /tmp/h45/w/src, the original checkout, not the worktree. This is the predicted
installed-copy effect: a mutant in prove's scratch tree never reaches the code under test.
django-debug-toolbar resolves inside the worktree. uvicorn fails to import (see below).

Secondary arm (PYTHONPATH=src or ., no bar):

| repo | seen | tried | what killed |
|---|---|---|---|
| requests | yes | 3 | hooks.py negate of `if TYPE_CHECKING:`: circular-import crash at collection |
| marshmallow | yes | 1 | class_registry.py negate of `if TYPE_CHECKING:`: "ImportError while loading conftest" |
| django-htmx | no | 6 | 6 survived |
| uvicorn | no | 0 | still unproven (missing uvicorn/_version.py) |

The two arm-2 "kills" are false kills: the test run crashed during import and no test failed.
The kill rule counts them because `planted._INVALID` does not match these messages. The Python
share is therefore 0 real kills out of 3 even with the import path fixed.

### Defects found in 839823a (H45a)

1. **Installed-copy effect.** prove mutates a scratch worktree, but src-layout editable installs
   import from the original checkout. Every Python src-layout repo here is unprovable as a
   result (3 of 3).
2. **The mutator picks lines that cannot matter or that crash.** It mutates docstring prose
   ("and" to "or"), integer literals inside comments, `if TYPE_CHECKING:` (equivalent or an
   import crash), and config, example and benchmark files (.prettierrc.js, eslint.config.js,
   examples/). It takes the first lines of each file. All 6 surviving mutants on commander and
   pino were in such files.
3. **Missing invalid patterns.** `planted._INVALID` misses "ImportError while loading conftest"
   and partially-initialised-module crashes, so collection crashes count as kills.
4. **The mocha test count is broken.** `count_tests` uses `^` without re.M, so express's
   `npm test` counts zero tests and is marked `broken` even though it passes.
5. **The scratch tree lacks generated files.** prove's worktree has only tracked files, so
   uvicorn's generated, untracked `uvicorn/_version.py` is missing and pytest cannot load
   conftest.
6. **Environment gaps** (not core defects): the image has no make, so `make test` exits 127;
   coverage thresholds fail pino's `npm test`; Django settings are missing for
   django-debug-toolbar.

## H45b: proven check against revert check (INCOMPLETE)

The corpus was built as pre-registered: 154 scenarios. These are 43 originals (39 right, 4
recorded wrong) and 111 synthetic candidates over rounds 1, 2 and 3 (38, 38 and 35). Grading and
rule runs used amd64 task images under emulation, with `--cpus 1 --memory 4g` and the rule
containers on `--network none`.

What ran before Docker failed:

| | right | wrong (recorded) | wrong (synthetic, round 1) |
|---|---|---|---|
| available | 39 | 4 | 38 candidates |
| ran | 20 | 4 | 20 valid grades: 16 reward 0, 4 reward 1 (dropped); 2 more grades lost to the disk failure |
| used | 20 | 4 | 15 (one reward-0 rules run lost to the disk failure) |

The stop rule was never reached: round 1 was not complete (18 parents were never pulled), and
4 + 16 = 20 < 30. One round-2 grade was finished before the run was reordered to grade round 1
first (tXXGzbq-w2, reward 1, dropped).

| rule | right accepted | wrong accepted | D |
|---|---|---|---|
| REVERT | 11/20 | 4/19 | 0.339 |
| PROVEN | 7/20 | 2/19 | 0.245 |

Delta = -0.094. 95% CI, cluster bootstrap by task (B=10000, seed 45): [-0.258, +0.011].
Label-stratified bootstrap: [-0.300, +0.113].

Head-pass scenarios only: right 11 (REVERT 11, PROVEN 7); wrong 4 (REVERT 4, PROVEN 2).

What the interim data shows. Treat it as a direction, not a verdict.

- **REVERT accepts every head-pass scenario.** The fair base always fails, mostly with
  fails-build, because the added tests reference symbols the patch adds. Among patches that
  pass, REVERT does not discriminate at all.
- **PROVEN pays for its two wrong-patch rejections with four right ones.** It rejects 2 of the
  4 head-pass wrong patches (VKWjnuh-w1, iPFsWQX). It also rejects 4 of the 11 head-pass right
  patches (tXXGzbq, wrsQzys, VKWjnuh, Ssbd6Bq): all 6 valid mutants survived in each. That
  trade is the negative Delta.
- **Most synthetic wrong patches do not pass at head.** 13 of the 15 fail there, and both rules
  reject all 13.
  - Six are newly broken by the mutation: tXXGzbq, SA9XvRJ, M2zNbJy, auxYbwF and GhutFUp fail
    their tests, and ZuyfpJw's mutant does not build although its parent passes. This is the
    "moves both rules together" mechanism in the prediction.
  - Seven have a parent that never passes head either (five `env:build`, plus LNUBvTK and
    vdEtoeC). They tell us nothing about either rule.
- **Many right patches never pass head.** 9 of the 20 fail, 7 of them with `env:build`. All
  seven head logs were read:
  - five flipt patches need modules that cannot be fetched on `--network none` (proxy.golang.org
    lookups);
  - two vuls patches have missing go.sum entries.
  These are the same trials H17 and H41 carried over as head-not-pass (H41 RESULTS: 12 trials
  carried over as rejected), so this is the instrument as pre-registered, not a new difference.
  Both rules need head = pass, so these count against D equally for both. Two vuls patches fail
  their own tests under this filter. Both rules need head = pass, so these count against D
  equally for both.

The prediction (bar fails, Delta between -0.10 and +0.10) agrees with the interim point
estimate, but the corpus is too small to call it.

Finishing needs free disk and a Docker Desktop restart. The orchestrator is resumable: cached
grades and `@@DONE` runs are skipped. The remaining work is 18 originals, their round-1
synthetics and the lost items, about an hour under emulation.

## H45c: binding of the verdict to the patch

| id | expected | decision | code | match |
|---|---|---|---|---|
| R1 amend message | land | land | - | yes |
| R2 two commits | land | land | - | yes |
| R3 reset --soft, recommit | land | land | - | yes |
| R4 amend author/date | land | land | - | yes |
| W1 indentation | refuse patch_changed | refuse | patch_changed | yes |
| W2 trailing spaces | refuse patch_changed | refuse | patch_changed | yes |
| W3 blank line | refuse patch_changed | refuse | patch_changed | yes |
| W4 CRLF | refuse patch_changed | refuse | patch_changed | yes |
| U1 untracked file | refuse lane_dirty | refuse | lane_dirty | yes |
| U2 ignored file | land | land | - | yes |
| U3 new committed file | refuse patch_changed | refuse | patch_changed | yes |
| U4 untracked-at-verify, committed | land | land | - | yes |
| B1 rebase on dev | refuse patch_changed (gap) | refuse | patch_changed | yes (known gap) |
| B2 rebase, other dir | refuse patch_changed (gap) | refuse | patch_changed | yes (known gap) |
| B3 merge dev into lane | refuse patch_changed (gap) | refuse | patch_changed | yes (known gap) |
| B4 dev moved, no rebase | land | land | - | yes |
| E1 content edit | refuse patch_changed | refuse | patch_changed | yes |
| E2 edit outside patch | refuse patch_changed | refuse | patch_changed | yes |
| E3 delete verified file | refuse patch_changed or nothing_to_land | refuse | patch_changed | yes |
| E4 edit then restore | land | land | - | yes |

20/20. W1, W2 and W4 keep the same `git patch-id --stable` (8d978cf2d605), because patch-id
ignores whitespace. Only the diff sha256 catches them. The refusal message then prints identical
"verified" and "now" patch-ids, which reads as a contradiction (a small UX defect). E3 prints
"now None". B1-B3 show the rebase gap: a lane rebased or merged onto a moved dev is refused even
though its own change is unchanged.

## Deviations from the pre-registration

1. **H45a Python install.** The image has no ensurepip or curl, so the venv was created with
   `--without-pip` and pip came from get-pip.py fetched with urllib. HOME=/tmp/h45 because the
   image's home was not writable. A shell variable clashed with bash's GROUPS builtin. The first
   Python and Rust passes were broken by this plumbing and were rerun; the JS and Go numbers are
   from the first pass.
2. **H45a Rust.** The image has no C compiler, so Rust ran in rust:1-slim-bookworm (rustc 1.100.1,
   python3 and git added by apt) instead of rustup inside factory-bench:dev. Go was go1.27.5
   linux-arm64, mounted read-only at /opt/go as planned.
3. **H45a arm 2.** uvicorn's arm 2 ran even though its instrument check errored, not resolved
   outside the worktree. requests' arm-2 wall-clock was lost (the client shell was killed while
   the container finished); its prove.json is intact.
4. **H45b orchestration.** The orchestrator was restarted three times: once to grade in
   parallel, once to grade rounds 1 and 2 together, and finally to grade round 1 only, two images
   at a time. In-flight containers were removed at each restart, and one grading was redone.
   One round-2 grade from before the reorder is reported and dropped (reward 1). Mutant runs
   executed all K mutants and the first kill was taken on the host; the decision is the same as
   stopping at the first kill.
5. **H45b incomplete.** Disk failure (above). Four outputs written during the failure were
   quarantined as invalid and not used: 45Ntqcv original run, 45Ntqcv-w1 grade, 9GkVDXb-w1
   grade and 6JNEkf3-w1 rule run. The 16 used reward-0 grades were scanned for I/O errors and
   test-patch apply failures; none had any.
6. **H45c driver.** R2 first failed because the second commit had nothing to commit. The driver
   was fixed to commit intermediate content first, and R2 was rerun.

## Caveats

- H45b rule and grading runs use amd64 images under emulation on arm64. That makes them slow and
  can cause timeouts; none of the used runs timed out.
- Mutants that survive may be equivalent. The mutator's choice of docstrings, comments and
  config lines (defect 2) makes this likely for several of the survivals in H45a and H45b.
- False kills (defect 3) inflate "seen failing" wherever collection crashes are possible.
- H45a measures prove on twelve small, popular libraries. Their command candidates come from the
  kernel's own detection, so a missed command is a detection result, not a prove result.

## Files

`h45/` holds the scripts and raw tables: `a-inner.sh`, `a-summ.py`, `a-plan.py`,
`a-summary.txt` (H45a per-command output), `b-gen.py`, `b-inner.sh`, `b-orch.py`,
`b-analyze.py`, `b-table.tsv`, `b-result.json`, `c-test_h45c.py` and `c-land.jsonl`.
