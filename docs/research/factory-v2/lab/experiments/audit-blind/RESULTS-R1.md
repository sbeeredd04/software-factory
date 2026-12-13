# Blind recall test: factory audit candidate stage

Detector under test: `factory audit collect <kind>`, branch `exp/dynamic-setup` at `340208d` (worktree `/private/tmp/claude-501/s/920867281542/scratchpad/dyn`).
This is the kernel candidate stage only; no model judge was run.

## Method

- Four repos built for this test, under `/private/tmp/claude-501/s/920867281542/scratchpad/audit-blind`: `py-inventory` (563 lines, argparse + Flask + entry points), `py-jobq` (514, click + importlib backends + `__all__`), `js-notes` (344, Express, CommonJS), `ts-dash` (350, React + TS, ESM). Each is git-initialised with one commit.
- Before the seeds were written, I read only the audit lines in `docs/ARCHITECTURE.md` and `factory audit --help`, and ran `collect` once on an empty probe repo to see the JSON format. I read no detector source, fixture, test or skill until every collect run had finished.
- Labels are in `labels/<repo>.labels.json`, kept outside the repos so the detector cannot see them. FROZEN.txt holds their sha256, the repo HEADs and the scoring rules, all written before the first run. Raw detector output is in `raw/`.
- Seeds: 78 defects (29 comments, 27 docs, 22 deadcode) and 105 look-alikes (30, 45, 30).
- Scoring follows FROZEN.txt: a match needs the same kind and file and a line within 2. Each candidate credits at most one label, the nearest one. For docs, the candidate's token must appear on the matched line. A file-scope dead module counts as hit when any deadcode candidate lands in that file. Candidates matching no label are counted separately; there was 1, `create_item` (a Flask route, in doubt[]).

## Results: findings[] only

| kind | lang | defects caught | recall | look-alikes flagged | flag rate |
| --- | --- | --- | --- | --- | --- |
| comments | py | 8/15 | 0.53 | 1/16 | 0.06 |
| comments | js | 4/14 | 0.29 | 1/14 | 0.07 |
| comments | all | 12/29 | 0.41 | 2/30 | 0.07 |
| docs | py | 6/14 | 0.43 | 0/22 | 0.00 |
| docs | js | 8/13 | 0.62 | 0/23 | 0.00 |
| docs | all | 14/27 | 0.52 | 0/45 | 0.00 |
| deadcode | py | 9/12 | 0.75 | 3/21 | 0.14 |
| deadcode | js | 6/10 | 0.60 | 1/9 | 0.11 |
| deadcode | all | 15/22 | 0.68 | 4/30 | 0.13 |

## Deadcode with doubt[] counted as candidates

| kind | lang | defects caught | recall | look-alikes flagged | flag rate |
| --- | --- | --- | --- | --- | --- |
| deadcode | py | 10/12 | 0.83 | 8/21 | 0.38 |
| deadcode | js | 6/10 | 0.60 | 1/9 | 0.11 |
| deadcode | all | 16/22 | 0.73 | 9/30 | 0.30 |

## Bar (pre-registered): pooled recall >= 0.8 per kind

| kind | pooled recall | bar |
| --- | --- | --- |
| comments | 12/29 = 0.41 | **FAIL** |
| docs | 14/27 = 0.52 | **FAIL** |
| deadcode | 15/22 = 0.68 (0.73 with doubt) | **FAIL** |

The bar failed for all three kinds. The seeded fixture's recall of 1.0 does not carry over to independently written seeds.

## Recall by defect sub-type (post-hoc, not pre-registered)

These categories are not in FROZEN.txt. Only the per-kind and per-language tables above were pre-registered.

The misses are mostly not near-misses. Whole classes of defect fall outside the rules.

| kind | sub-type | caught |
| --- | --- | --- |
| comments | TODO/FIXME/XXX with no ticket | 5/6 (the miss is a JSX block comment) |
| comments | comment restating the next line | 6/13 (word-overlap threshold of 0.75 and the WHY keep-list) |
| comments | commented-out code | 1/10 (there is no rule; the one hit was an accidental restates_code match) |
| docs | missing repo path | 8/9 |
| docs | missing npm script / make target | 5/5 |
| docs | missing project CLI subcommand | 0/2 |
| docs | missing CLI flag or component prop | 0/5 |
| docs | removed function/method | 1/6 (only `name()` with empty parens is checked) |
| deadcode | Python top-level function | 7/8 (8/8 with doubt) |
| deadcode | Python method | 0/2 (methods are not analysed) |
| deadcode | Python module | 2/2 |
| deadcode | ESM export (TS) | 5/5 |
| deadcode | CommonJS export / function / module | 1/5 (`module.exports = {...}` and commented-out lines count as uses) |

## Deadcode sensitivity

- As pre-registered: 15/22 = 0.68 from findings[], 16/22 = 0.73 counting doubt[]. FAIL either way.
- The operative figure is findings[] (0.68). The `factory:audit` skill (`plugins/factory/skills/audit/SKILL.md`, step 3) keeps doubt[] candidates out "unless the file proves them".
- Most favourable reading: count doubt[] and drop the two method seeds as out of scope. That gives 16/20 = 0.80, with Python at 10/10. The whole remaining gap is CommonJS (1/5).
- Comments (0.41) and docs (0.52) fail on any reading.

## Every missed defect

| kind | location | seed | why the candidate stage missed it |
| --- | --- | --- | --- |
| docs | `py-inventory/README.md:20` | --sort flag does not exist | flag `--sort` inside a fenced block; CLI flags are never checked against the argparse definitions |
| docs | `py-inventory/README.md:23` | scripts/seed_db.py does not exist | `python scripts/seed_db.py`: `_path_problem` judges a path only when its first segment is an existing top-level entry (`repo.tops`); `scripts/` does not exist |
| docs | `py-inventory/README.md:36` | --by-location flag does not exist | flag `--by-location`; flags not checked |
| docs | `py-inventory/docs/usage.md:14` | Store.bulk_import does not exist | `Store.bulk_import(rows)`: removed_symbol only matches calls written with empty parens `name()` |
| docs | `py-inventory/docs/usage.md:17` | round_half_even_cents does not exist | dotted name `inventory.pricing.round_half_even_cents` without parens, not a path, never checked |
| comments | `py-inventory/inventory/models.py:30` | restates code | restates_code overlap 2/3 (multiply not in code) under the 0.75 threshold |
| comments | `py-inventory/inventory/store.py:31` | restates code | restates_code overlap 2/3 ("over") under 0.75 |
| deadcode | `py-inventory/inventory/store.py:85` | unused private method | unused method; Python detector only checks module top-level defs and classes |
| comments | `py-inventory/inventory/store.py:91` | commented-out code block | commented-out code block; no rule for commented-out code |
| comments | `py-inventory/inventory/reports.py:24` | commented-out debug code | commented-out `print(...)`; no rule for commented-out code |
| docs | `py-jobq/README.md:26` | --max-jobs flag does not exist | flag `--max-jobs`; flags not checked |
| docs | `py-jobq/README.md:27` | no ls command; command is status | missing subcommand `jobq ls`; project CLI subcommands not checked |
| docs | `py-jobq/README.md:40` | set_jitter does not exist | `set_jitter(fraction)` has arguments, so the empty-parens call rule does not fire |
| comments | `py-jobq/jobq/registry.py:35` | restates code | "sort the names" vs `return sorted(_TASKS)`: "sort" does not match "sorted" and "name" is absent, overlap 0/2 |
| comments | `py-jobq/jobq/queue.py:71` | commented-out code block | commented-out code block; no rule |
| deadcode | `py-jobq/jobq/backends/sqlite.py:36` | unreferenced method | unused method; methods are not checked |
| comments | `py-jobq/jobq/scheduler.py:17` | commented-out debug code | commented-out `print(...)`; no rule |
| deadcode | `py-jobq/jobq/cli.py:47` | unreferenced helper | in doubt[] only, with the summary "the file looks names up at run time": cli.py imports `importlib`, so every unreferenced def in the file goes to doubt |
| docs | `js-notes/README.md:17` | --read-only flag does not exist | flag `--read-only`; flags not checked |
| docs | `js-notes/README.md:30` | no import command | missing bin subcommand `notes-admin import`; not checked |
| docs | `js-notes/docs/api.md:8` | noteHistory does not exist | bare identifier `noteHistory` (no parens, no path); not checked |
| comments | `js-notes/src/app.js:22` | commented-out code | commented-out `app.use(...)`; no rule |
| comments | `js-notes/src/store.js:44` | restates code | "loop through notes": "through" unmatched, overlap 2/3 |
| comments | `js-notes/src/routes/notes.js:25` | restates code | "return 201" has one word of 2+ letters; restates needs >= 2 |
| deadcode | `js-notes/src/routes/notes.js:40` | defined, never registered or exported | `updateNote` is named in a commented-out line, which the JS reference count treats as a use |
| comments | `js-notes/src/routes/notes.js:51` | commented-out code | commented-out `router.put(...)`; no rule |
| deadcode | `js-notes/src/lib/slug.js:13` | exported but never imported | CommonJS `module.exports = { unslugify }` counts as a reference; exports are not traced to importers |
| deadcode | `js-notes/src/lib/validate.js:15` | exported but never imported | same: `module.exports = { isEmail }` counts as a reference |
| deadcode | `js-notes/src/lib/legacyAuth.js:1` | module never required | whole module never required, but `checkToken` appears in its own module.exports, so counted as used |
| comments | `js-notes/scripts/seed.js:9` | commented-out debug code | commented-out `console.log(...)`; no rule |
| docs | `ts-dash/README.md:26` | streamSeries does not exist | `streamSeries(name)` has arguments; empty-parens rule only |
| docs | `ts-dash/README.md:38` | no compact prop | missing React prop `compact`; not checked |
| comments | `ts-dash/src/client.ts:47` | restates code | "parse the json": "parse" not in code, overlap 1/2 |
| comments | `ts-dash/src/format.ts:12` | restates code | "until" is on the WHY keep-list, so the comment is kept as explanatory |
| comments | `ts-dash/src/format.ts:32` | commented-out code block | commented-out function; no rule |
| comments | `ts-dash/src/components/Dashboard.tsx:26` | vague TODO noise | JSX block comment `{/* TODO cleanup */}`; JS/TSX scanning looks only for the `//` marker (`_scanned_comments`), so `/* */` block comments are never seen |
| comments | `ts-dash/src/components/Chart.tsx:32` | commented-out code | commented-out `const DEBUG = true`; no rule |

## Look-alikes flagged (a cost for the judge, not a fail)

Candidate-stage flag rate: comments 2/30, docs 0/45, deadcode 4/30 in findings[], plus 5 more deadcode look-alikes in doubt[].

- `deadcode py-inventory/inventory/commands.py:13,19,29` (`cmd_add`, `cmd_list`, `cmd_low`, medium confidence): these are reached through `getattr(commands, f"cmd_{...}")` in `cli.py`. The dynamic-lookup check is per file, so the dispatch in another module is not seen.
- `deadcode ts-dash/src/widgets/sparkline.tsx:4` (default export, medium): loaded with `import('../widgets/' + w + '.tsx')`, so the name is never written out.
- `comments py-jobq/jobq/registry.py:21` `# type: ignore[attr-defined]` was flagged as a bare suppression. The error code is the justification; a reviewer would keep it.
- `comments js-notes/src/middleware/errors.js:4` `eslint-disable-next-line no-unused-vars` was flagged as bare, but its reason is on the line above.
- doubt[] (decorated): Flask `list_items`, `get_item`, `handle_value_error` and click `worker`, `status`. All five are correctly held as doubt, not dead.

The deadcode look-alike rate flatters the detector. `Store.debug_dump` and the `export`/`count` methods in `notes-admin.js` passed only because methods are never analysed, which is the same gap behind the two missed method seeds. They are not counted below as handled correctly.

Look-alikes handled correctly included every licence header, docstring, doctest, why-comment, `noqa` pragma with a reason and `@ts-expect-error` with a reason. All 45 docs look-alikes passed. So did `__all__` names, console_scripts and entry-point-group targets, the pytest fixtures, test-only uses, the importlib-loaded Backend classes, Express handlers passed to the router, JSX-only components.

## Caveats

- I wrote both the seeds and the labels, so the seed style reflects one author. The sub-type table matters more than the pooled number.
- Deadcode n is small: 12 Python and 10 JS defects.
- Nothing was edited in the detector and nothing was committed or pushed in the factory repo.
