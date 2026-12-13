# Audit detectors on the frozen held-out set: before

Factory checkout: `/private/tmp/claude-501/s/920867281542/scratchpad/audit-before` at `340208d71865b6d4daf8e18226391719287155c0`.
Rule: caught if a candidate of the same kind in the same file is within +-2 lines. Deadcode counts findings[] only; doubt[] is a separate column. Bar: recall >= 0.8 per kind.

The +-2 window spans adjacent labels (seeds often put a look-alike on the line next to a defect), so one candidate can count for both. The 'nearest' columns credit each candidate only to its closest label in the same file (ties go to the defect). The bar is judged on the +-2 rule.

| kind | language | recall on defects (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) | defects in doubt[] | look-alikes in doubt[] |
|---|---|---|---|---|---|---|---|
| comments | javascript | 2/15 = 0.13 | 2/15 = 0.13 | 0/18 = 0.00 | 0/18 = 0.00 | - | - |
| comments | python | 2/15 = 0.13 | 2/15 = 0.13 | 2/17 = 0.12 | 2/17 = 0.12 | - | - |
| comments | typescript | 1/7 = 0.14 | 1/7 = 0.14 | 0/7 = 0.00 | 0/7 = 0.00 | - | - |
| comments | **all** | 5/37 = 0.14 | 5/37 = 0.14 | 2/42 = 0.05 | 2/42 = 0.05 | - | - |
| docs | markdown | 13/43 = 0.30 | 13/43 = 0.30 | 13/47 = 0.28 | 0/47 = 0.00 | - | - |
| docs | **all** | 13/43 = 0.30 | 13/43 = 0.30 | 13/47 = 0.28 | 0/47 = 0.00 | - | - |
| deadcode | javascript | 4/8 = 0.50 | 4/8 = 0.50 | 2/6 = 0.33 | 2/6 = 0.33 | 0/8 = 0.00 | 0/6 = 0.00 |
| deadcode | python | 5/10 = 0.50 | 5/10 = 0.50 | 0/18 = 0.00 | 0/18 = 0.00 | 1/10 = 0.10 | 8/18 = 0.44 |
| deadcode | typescript | 4/4 = 1.00 | 4/4 = 1.00 | 0/5 = 0.00 | 0/5 = 0.00 | 0/4 = 0.00 | 0/5 = 0.00 |
| deadcode | **all** | 13/22 = 0.59 | 13/22 = 0.59 | 2/29 = 0.07 | 2/29 = 0.07 | 1/22 = 0.05 | 8/29 = 0.28 |

## Bar

- comments: recall 0.14 -> FAIL
- docs: recall 0.30 -> FAIL
- deadcode: recall 0.59 -> FAIL

## Every missed defect

| kind | repo | file:line | note | in doubt[] | other findings in the same file |
|---|---|---|---|---|---|
| comments | habit-board | src/App.tsx:19 | restates preventDefault |  |  |
| comments | habit-board | src/App.tsx:43 | commented-out JSX block |  |  |
| comments | habit-board | src/components/HabitList.tsx:17 | JSX comment restating the map |  |  |
| comments | habit-board | src/components/HabitRow.tsx:26 | JSX comment restating the element below |  |  |
| comments | habit-board | src/hooks/useHabits.ts:26 | restates the ternary |  |  |
| comments | habit-board | src/lib/date.ts:27 | restates the while loop |  |  |
| docs | habit-board | README.md:10 | no storybook script |  | 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| docs | habit-board | README.md:15 | env var not read anywhere |  | 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| docs | habit-board | README.md:17 | config key does not exist |  | 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| docs | habit-board | README.md:22 | compact prop does not exist |  | 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| docs | habit-board | README.md:23 | onArchive prop does not exist |  | 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| comments | mdlinkcheck | bin/cli.js:38 | restates the return |  | 33:FIXME |
| comments | mdlinkcheck | src/check.js:43 | restates the ternary |  |  |
| comments | mdlinkcheck | src/check.js:71 | restates the filter |  |  |
| comments | mdlinkcheck | src/check.js:80 | commented-out code block |  |  |
| comments | mdlinkcheck | src/extract.js:37 | restates the assignment |  |  |
| docs | mdlinkcheck | README.md:11 | --fix flag does not exist |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:12 | --concurrency flag does not exist |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:15 | no junit reporter |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:20 | config key and file not read anywhere |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:21 | env var not read anywhere |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:30 | checkUrl does not exist |  | 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:31 | createChecker does not exist (no parens) |  | 37:src/rules/ does not exist |
| deadcode | mdlinkcheck | src/cache.js:1 | module imported nowhere |  | 4:loadCache is never referenced; 12:saveCache is never referenced |
| deadcode | mdlinkcheck | src/check.js:6 | exported constant never imported |  |  |
| comments | notify-svc | src/channels/webhook.js:8 | restates the setTimeout line |  |  |
| comments | notify-svc | src/lib/templates.js:17 | restates the return |  |  |
| comments | notify-svc | src/routes/messages.js:29 | restates Promise.allSettled |  |  |
| comments | notify-svc | src/routes/messages.js:52 | commented-out route block |  |  |
| comments | notify-svc | src/server.js:13 | restates express.json() |  |  |
| docs | notify-svc | README.md:20 | env var not read anywhere |  | 11:npm run migrate: package.json has no script 'migrate'; 44:src/workers/ does not exist |
| docs | notify-svc | README.md:23 | config key does not exist |  | 11:npm run migrate: package.json has no script 'migrate'; 44:src/workers/ does not exist |
| docs | notify-svc | README.md:37 | purge subcommand does not exist |  | 11:npm run migrate: package.json has no script 'migrate'; 44:src/workers/ does not exist |
| docs | notify-svc | README.md:39 | flag does not exist |  | 11:npm run migrate: package.json has no script 'migrate'; 44:src/workers/ does not exist |
| deadcode | notify-svc | src/lib/legacyQueue.js:1 | module required nowhere |  |  |
| deadcode | notify-svc | src/lib/templates.js:30 | exported but never imported anywhere |  |  |
| comments | retrykit | retrykit/core.py:63 | restates the for statement |  |  |
| comments | retrykit | retrykit/core.py:75 | restates sleep call |  |  |
| comments | retrykit | retrykit/core.py:111 | commented-out code block |  |  |
| comments | retrykit | retrykit/strategies.py:44 | restates the yield |  |  |
| docs | retrykit | README.md:14 | retry_async does not exist (no parens) |  | 26:retrykit/contrib/requests.py does not exist |
| docs | retrykit | README.md:15 | parameter is named cap; max_delay does not exist |  | 26:retrykit/contrib/requests.py does not exist |
| docs | retrykit | README.md:20 | no fibonacci strategy is registered |  | 26:retrykit/contrib/requests.py does not exist |
| docs | retrykit | README.md:31 | env var not read anywhere |  | 26:retrykit/contrib/requests.py does not exist |
| deadcode | retrykit | retrykit/compat.py:1 | module imported nowhere |  | 7:monotonic_ms is never referenced |
| deadcode | retrykit | retrykit/core.py:28 | method never called |  | 32:Deadline is never referenced |
| comments | stockctl | stockctl/cli.py:46 | restates the branch |  | 92:TODO |
| comments | stockctl | stockctl/cli.py:105 | commented-out command |  | 92:TODO |
| comments | stockctl | stockctl/report.py:41 | restates the return line |  |  |
| comments | stockctl | stockctl/store.py:47 | restates the next line |  |  |
| comments | stockctl | stockctl/store.py:71 | commented-out code block |  |  |
| docs | stockctl | README.md:16 | export subcommand does not exist |  | 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:17 | --warehouse flag does not exist |  | 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:23 | env var not read anywhere |  | 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:26 | config key and config file do not exist |  | 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:37 | function does not exist (with parens) |  | 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:38 | method does not exist (no parens) |  | 44:stockctl/importers/ does not exist |
| deadcode | stockctl | stockctl/legacy_csv.py:1 | whole module is imported nowhere |  | 10:import_rows is never referenced |
| deadcode | stockctl | stockctl/report.py:45 | unreferenced function | yes |  |
| deadcode | stockctl | stockctl/store.py:63 | method never called anywhere |  |  |
| comments | weatherdash | app.py:43 | restates the assignment |  |  |
| comments | weatherdash | static/app.js:21 | restates the computation |  |  |
| comments | weatherdash | static/app.js:39 | commented-out code block |  |  |
| comments | weatherdash | static/format.js:9 | restates the return |  |  |
| comments | weatherdash | weather/cache.py:27 | restates the assignment |  |  |
| comments | weatherdash | weather/providers.py:69 | commented-out code block |  | 41:TODO: fix |
| comments | weatherdash | weather/units.py:9 | restates the return |  |  |
| docs | weatherdash | README.md:11 | --days option does not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:12 | command is named clear-cache; purge-cache does not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:19 | env var and provider do not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:22 | config key not read anywhere |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |

## Every flagged look-alike (false positive)

| kind | repo | file:line | note | candidate | nearest label owns it |
|---|---|---|---|---|---|
| docs | habit-board | README.md:25 | hook exists | 26:removed_symbol | no |
| docs | habit-board | README.md:30 | directory exists | 31:stale_path | no |
| docs | mdlinkcheck | README.md:36 | directory exists | 37:stale_path | no |
| deadcode | mdlinkcheck | src/reporters/json.js:1 | default export loaded through dynamic import by name | 1:unreferenced | yes |
| deadcode | mdlinkcheck | src/reporters/text.js:1 | default export loaded through dynamic import by name | 1:unreferenced | yes |
| docs | notify-svc | docs/api.md:12 | render exists | 13:removed_symbol | no |
| docs | notify-svc | README.md:9 | start script exists | 11:dead_command | no |
| docs | notify-svc | README.md:43 | directory exists | 44:stale_path | no |
| docs | retrykit | docs/strategies.md:14 | get_strategy exists | 15:removed_symbol | no |
| docs | retrykit | docs/strategies.md:20 | file exists | 21:stale_path | no |
| docs | retrykit | README.md:25 | hook module exists | 26:stale_path | no |
| comments | stockctl | tests/test_store.py:7 | reasoned suppression | 8:bare_suppression, 9:bare_suppression | yes |
| docs | stockctl | README.md:42 | path exists | 44:stale_path | no |
| docs | stockctl | README.md:43 | path exists | 44:stale_path | no |
| comments | weatherdash | tests/test_app.py:5 | reasoned suppression | 7:bare_suppression | yes |
| docs | weatherdash | README.md:30 | file and function exist | 31:stale_path | no |
| docs | weatherdash | README.md:32 | file and function exist | 31:stale_path, 33:removed_symbol, 34:stale_path | no |

## Findings matching no label

Not scored; listed so unlabelled noise is visible.

| kind | repo | path:line | rule | summary |
|---|---|---|---|---|
| deadcode | mdlinkcheck | src/cache.js:4 | unreferenced | loadCache is never referenced |
| deadcode | mdlinkcheck | src/cache.js:12 | unreferenced | saveCache is never referenced |
| deadcode | mdlinkcheck | src/reporters/github.js:3 | unreferenced | githubReporter is never referenced |
| deadcode | retrykit | retrykit/compat.py:7 | unreferenced | monotonic_ms is never referenced |
| deadcode | stockctl | stockctl/legacy_csv.py:10 | unreferenced | import_rows is never referenced |
| comments | weatherdash | tests/test_app.py:8 | bare_suppression | noqa: E402 |
| comments | weatherdash | tests/test_app.py:9 | bare_suppression | noqa: E402 |
