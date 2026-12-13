# H43b extension: docs and deadcode precision (plus comments coverage) on 6 new real repos

Pre-registered 2026-12-13, before any run of this extension. Approved by team-lead after H43b (RESULTS.md) left docs (n=4) and deadcode (n=3) undecided.

## Repos

| role | repo | URL | commit | commit date | licence | tracked text lines | py/js/ts lines | md/rst lines |
|---|---|---|---|---|---|---|---|---|
| Python | marshmallow | https://github.com/marshmallow-code/marshmallow | 6467453a50008eb489713c61875ba6645646b305 | 2026-12-12 | MIT | 23791 | 15724 | 7463 |
| Python | uvicorn | https://github.com/encode/uvicorn | e6a0beeff64f1ebb94f68d98069b1e8d37045827 | 2026-12-12 | BSD-3-Clause | 22177 | 17566 | 3620 |
| JS (+ .d.ts) | commander | https://github.com/tj/commander.js | 1000d9999b5390900577a46f7fd51e9f8a1ec9b5 | 2026-12-10 | MIT | 26681 | 20944 | 4988 |
| JS (+ .d.ts) | pino | https://github.com/pinojs/pino | 8faeddc588a19343ddd4e901c99de6809d5d4dab | 2026-11-27 | MIT | 25253 | 19427 | 5110 |
| mixed (Python + JS + reST docs) | django-htmx | https://github.com/adamchainz/django-htmx | 393546a27b4c017769439484c362ac1498adbb95 | 2026-12-09 | MIT | 21122 | 18029 | 1726 |
| mixed (Python + JS + SCSS + HTML templates + reST docs) | sphinx_rtd_theme | https://github.com/readthedocs/sphinx_rtd_theme | 795de79c8b311592f5863a25307d85924bf52164 | 2026-01-12 | MIT | 7603 | 1067 | 3049 |

Line counts exclude images, fonts, lock files, .min.*, .map, .po/.pot/.mo. None of the six has an AGENTS.md or CLAUDE.md. Clones are --depth 1 at the commit shown, in repos-ext/<name>. Only `git archive HEAD` enters a container.
Selection: 3k-30k tracked text lines, permissive licence, substantial docs. Candidates measured and rejected for size: httpx 33.4k, click 40.7k, starlette 30.1k (also has an agent instructions file), django-unicorn 33.3k, flask-admin 56.7k, got 91.3k, typer 51.2k, pywebview 130.8k. Rejected because they are too small or have thin docs: django-crispy-forms, itsdangerous.
django-htmx vendors htmx JS (src/django_htmx/static/**, about 12.6k lines). It stays in the repo as is.

## Protocol (same as H43b unless stated)

- Prompts: the frozen comments, docs and deadcode files (hashes in VERIFY.sha256), with the same verifier prompt template (verify.txt, f8187a86...).
- Runner: run_one_ext.sh. It is run_one.sh with SRC=repos-ext and names audit-real-ext-*. Same image, model, flags and limits. Parallelism is at most 3.
- All three kinds run per repo. Comments are run for coverage only. Their precision is also verified and reported, but this extension's decision is about docs and deadcode.
- Failure handling and chunking are the same as REPOS.md.
- Stop rule: stop launching audit runs at $7 total; the cap is $10.
- Verification:
  - Every docs and deadcode finding is checked when there are 40 or fewer per kind pooled; otherwise a sample of 40 is drawn (seed 43, proportional per repo). Comments are sampled to at most 40 the same way.
  - Judge 1 (my own check) labels are written before verifier outputs are opened.
  - Judge 2 is a verifier container per repo-kind.
  - The final label is true only when both judges say true. Strict precision counts unclear as false; lenient precision excludes unclear.
- Bar: strict precision >= 0.8 per kind.
- n target: >= 20 findings per kind, pooled across these 6 repos. A pooled result with H43b's 3 repos is also reported. If a kind ends below n=20, it is reported as underpowered; no repos are added after the results are seen.

## Coverage measure (comments run)

The denominator is computed by grep on the host, with these rules fixed in advance (script coverage.py):
- Files: tracked .py .pyi .js .mjs .cjs .ts .tsx, excluding *.min.*. Reported with and without vendored files (django-htmx src/django_htmx/static/**).
- Reasonless suppression: a line with noqa, type: ignore, pyright: ignore, pylint: disable, eslint-disable(-next-line|-line), @ts-ignore, @ts-expect-error, nolint, or istanbul/c8 ignore, where:
  - nothing follows the directive and its codes on the same line (no trailing "# ..." comment, no eslint " -- " description, no text after a ts directive), and
  - the previous non-blank line is not a comment line.
- TODO without ticket: TODO, FIXME, XXX or HACK as an uppercase word after a comment marker (#, //, /*, or a leading *), where the line has no ticket or owner: no #123, no URL, no ABC-123, no TODO(name).
- Caught means the model's comments run reported a finding (any rule) in the same file within +-2 lines.
- Coverage is reported per repo and pooled: caught / denominator for each of the two classes.
