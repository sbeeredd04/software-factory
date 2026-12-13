# Audit detectors on the frozen held-out set: after

Factory checkout: `/private/tmp/claude-501/s/920867281542/scratchpad/audit-after` at `56aa66ea2ccc612bc0dcb50b685680259054cd9b`.
Rule: caught if a candidate of the same kind in the same file is within +-2 lines. Deadcode counts findings[] only; doubt[] is a separate column. Bar: recall >= 0.8 per kind.

The +-2 window spans adjacent labels (seeds often put a look-alike on the line next to a defect), so one candidate can count for both. The 'nearest' columns credit each candidate only to its closest label in the same file (ties go to the defect). The bar is judged on the +-2 rule.

| kind | language | recall on defects (+-2) | recall (nearest) | look-alikes flagged (+-2) | look-alikes flagged (nearest) | defects in doubt[] | look-alikes in doubt[] |
|---|---|---|---|---|---|---|---|
| comments | javascript | 7/15 = 0.47 | 7/15 = 0.47 | 0/18 = 0.00 | 0/18 = 0.00 | - | - |
| comments | python | 10/15 = 0.67 | 10/15 = 0.67 | 3/17 = 0.18 | 2/17 = 0.12 | - | - |
| comments | typescript | 4/7 = 0.57 | 4/7 = 0.57 | 0/7 = 0.00 | 0/7 = 0.00 | - | - |
| comments | **all** | 21/37 = 0.57 | 21/37 = 0.57 | 3/42 = 0.07 | 2/42 = 0.05 | - | - |
| docs | markdown | 27/43 = 0.63 | 23/43 = 0.53 | 22/47 = 0.47 | 0/47 = 0.00 | - | - |
| docs | **all** | 27/43 = 0.63 | 23/43 = 0.53 | 22/47 = 0.47 | 0/47 = 0.00 | - | - |
| deadcode | javascript | 7/8 = 0.88 | 7/8 = 0.88 | 0/6 = 0.00 | 0/6 = 0.00 | 0/8 = 0.00 | 3/6 = 0.50 |
| deadcode | python | 8/10 = 0.80 | 8/10 = 0.80 | 2/18 = 0.11 | 2/18 = 0.11 | 0/10 = 0.00 | 7/18 = 0.39 |
| deadcode | typescript | 4/4 = 1.00 | 4/4 = 1.00 | 0/5 = 0.00 | 0/5 = 0.00 | 0/4 = 0.00 | 0/5 = 0.00 |
| deadcode | **all** | 19/22 = 0.86 | 19/22 = 0.86 | 2/29 = 0.07 | 2/29 = 0.07 | 0/22 = 0.00 | 10/29 = 0.34 |

## Bar

- comments: recall 0.57 -> FAIL
- docs: recall 0.63 -> FAIL
- deadcode: recall 0.86 -> PASS

## Every missed defect

| kind | repo | file:line | note | in doubt[] | other findings in the same file |
|---|---|---|---|---|---|
| comments | habit-board | src/App.tsx:19 | restates preventDefault |  | 43:3 commented-out code line(s) from line 43 |
| comments | habit-board | src/hooks/useHabits.ts:26 | restates the ternary |  |  |
| comments | habit-board | src/lib/date.ts:27 | restates the while loop |  |  |
| docs | habit-board | README.md:10 | no storybook script |  | 17:weekStartsOn is defined nowhere in the source; 23:onArchive is defined nowhere in the source; 26:exportCsv() is defined nowhere in the source; 31:src/pages/ does not exist |
| comments | mdlinkcheck | bin/cli.js:38 | restates the return |  | 33:FIXME |
| comments | mdlinkcheck | src/check.js:43 | restates the ternary |  | 80:3 commented-out code line(s) from line 80 |
| comments | mdlinkcheck | src/check.js:71 | restates the filter |  | 80:3 commented-out code line(s) from line 80 |
| docs | mdlinkcheck | README.md:11 | --fix flag does not exist |  | 20:ignorePatterns is defined nowhere in the source; 30:checkUrl(url) is defined nowhere in the source; 31:createChecker is defined nowhere in the source; 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:12 | --concurrency flag does not exist |  | 20:ignorePatterns is defined nowhere in the source; 30:checkUrl(url) is defined nowhere in the source; 31:createChecker is defined nowhere in the source; 37:src/rules/ does not exist |
| docs | mdlinkcheck | README.md:15 | no junit reporter |  | 20:ignorePatterns is defined nowhere in the source; 30:checkUrl(url) is defined nowhere in the source; 31:createChecker is defined nowhere in the source; 37:src/rules/ does not exist |
| deadcode | mdlinkcheck | src/check.js:6 | exported constant never imported |  |  |
| comments | notify-svc | src/channels/webhook.js:8 | restates the setTimeout line |  |  |
| comments | notify-svc | src/lib/templates.js:17 | restates the return |  |  |
| comments | notify-svc | src/routes/messages.js:29 | restates Promise.allSettled |  | 54:3 commented-out code line(s) from line 54 |
| docs | notify-svc | README.md:20 | env var not read anywhere |  | 11:npm run migrate: no package.json has a script 'migrate'; 23:channels.sms.retryLimit is defined nowhere in the source; 44:src/workers/ does not exist |
| docs | notify-svc | README.md:37 | purge subcommand does not exist |  | 11:npm run migrate: no package.json has a script 'migrate'; 23:channels.sms.retryLimit is defined nowhere in the source; 44:src/workers/ does not exist |
| docs | notify-svc | README.md:39 | flag does not exist |  | 11:npm run migrate: no package.json has a script 'migrate'; 23:channels.sms.retryLimit is defined nowhere in the source; 44:src/workers/ does not exist |
| docs | retrykit | README.md:20 | no fibonacci strategy is registered |  | 14:retry_async is defined nowhere in the source; 26:retrykit/contrib/requests.py does not exist |
| docs | retrykit | README.md:31 | env var not read anywhere |  | 14:retry_async is defined nowhere in the source; 26:retrykit/contrib/requests.py does not exist |
| deadcode | retrykit | retrykit/compat.py:1 | module imported nowhere |  | 7:monotonic_ms is never referenced |
| comments | stockctl | stockctl/cli.py:46 | restates the branch |  | 92:TODO; 107:2 commented-out code line(s) from line 107 |
| comments | stockctl | stockctl/report.py:41 | restates the return line |  |  |
| docs | stockctl | README.md:16 | export subcommand does not exist |  | 26:low_stock_threshold is defined nowhere in the source; 37:load_inventory(path) is defined nowhere in the source; 38:Store.compact is defined nowhere in the source; 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:17 | --warehouse flag does not exist |  | 26:low_stock_threshold is defined nowhere in the source; 37:load_inventory(path) is defined nowhere in the source; 38:Store.compact is defined nowhere in the source; 44:stockctl/importers/ does not exist |
| docs | stockctl | README.md:23 | env var not read anywhere |  | 26:low_stock_threshold is defined nowhere in the source; 37:load_inventory(path) is defined nowhere in the source; 38:Store.compact is defined nowhere in the source; 44:stockctl/importers/ does not exist |
| deadcode | stockctl | stockctl/legacy_csv.py:1 | whole module is imported nowhere |  | 10:import_rows is never referenced |
| comments | weatherdash | app.py:43 | restates the assignment |  |  |
| comments | weatherdash | static/app.js:21 | restates the computation |  | 39:3 commented-out code line(s) from line 39 |
| comments | weatherdash | static/format.js:9 | restates the return |  |  |
| comments | weatherdash | weather/cache.py:27 | restates the assignment |  |  |
| comments | weatherdash | weather/units.py:9 | restates the return |  |  |
| docs | weatherdash | README.md:11 | --days option does not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:12 | command is named clear-cache; purge-cache does not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:19 | env var and provider do not exist |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |
| docs | weatherdash | README.md:22 | config key not read anywhere |  | 31:weather/geocode.py does not exist; 33:renderCurrent() is defined nowhere in the source; 34:static/vendor/ does not exist |

## Every flagged look-alike (false positive)

| kind | repo | file:line | note | candidate | nearest label owns it |
|---|---|---|---|---|---|
| docs | habit-board | README.md:16 | config key exists | 17:removed_symbol | no |
| docs | habit-board | README.md:21 | props exist | 23:removed_symbol | no |
| docs | habit-board | README.md:25 | hook exists | 23:removed_symbol, 26:removed_symbol | no |
| docs | habit-board | README.md:30 | directory exists | 31:stale_path | no |
| docs | mdlinkcheck | README.md:19 | flag and env var exist | 20:removed_symbol | no |
| docs | mdlinkcheck | README.md:29 | checkDir exists | 30:removed_symbol, 31:removed_symbol | no |
| docs | mdlinkcheck | README.md:32 | subpath export and function exist | 30:removed_symbol, 31:removed_symbol | no |
| docs | mdlinkcheck | README.md:36 | directory exists | 37:stale_path | no |
| docs | notify-svc | docs/api.md:12 | render exists | 13:removed_symbol | no |
| docs | notify-svc | README.md:9 | start script exists | 11:dead_command | no |
| docs | notify-svc | README.md:22 | config key exists | 23:removed_symbol | no |
| docs | notify-svc | README.md:43 | directory exists | 44:stale_path | no |
| comments | retrykit | retrykit/core.py:77 | reasoned inline comment | 75:restates_code | no |
| docs | retrykit | docs/strategies.md:14 | get_strategy exists | 15:removed_symbol | no |
| docs | retrykit | docs/strategies.md:20 | file exists | 21:stale_path | no |
| docs | retrykit | README.md:13 | function exists | 14:removed_symbol | no |
| docs | retrykit | README.md:25 | hook module exists | 26:stale_path | no |
| comments | stockctl | tests/test_store.py:7 | reasoned suppression | 8:bare_suppression, 9:bare_suppression | yes |
| docs | stockctl | README.md:25 | reorder_level key and low subcommand exist | 26:removed_symbol | no |
| docs | stockctl | README.md:36 | Store.open exists | 37:removed_symbol, 38:removed_symbol | no |
| docs | stockctl | README.md:42 | path exists | 44:stale_path | no |
| docs | stockctl | README.md:43 | path exists | 44:stale_path | no |
| deadcode | stockctl | stockctl/report.py:21 | reached through globals() lookup in render() | 21:unreferenced | yes |
| deadcode | stockctl | stockctl/report.py:29 | reached through globals() lookup in render() | 29:unreferenced | yes |
| comments | weatherdash | tests/test_app.py:5 | reasoned suppression | 7:bare_suppression | yes |
| docs | weatherdash | README.md:30 | file and function exist | 31:stale_path | no |
| docs | weatherdash | README.md:32 | file and function exist | 31:stale_path, 33:removed_symbol, 34:stale_path | no |

## Findings matching no label

Not scored; listed so unlabelled noise is visible.

| kind | repo | path:line | rule | summary |
|---|---|---|---|---|
| deadcode | mdlinkcheck | src/cache.js:4 | unreferenced | loadCache is never referenced |
| deadcode | mdlinkcheck | src/cache.js:12 | unreferenced | saveCache is never referenced |
| deadcode | notify-svc | src/lib/legacyQueue.js:4 | unreferenced | LegacyQueue is never referenced |
| deadcode | retrykit | retrykit/compat.py:7 | unreferenced | monotonic_ms is never referenced |
| deadcode | retrykit | retrykit/core.py:38 | unreferenced | remaining is never referenced |
| deadcode | stockctl | stockctl/legacy_csv.py:10 | unreferenced | import_rows is never referenced |
| deadcode | stockctl | stockctl/report.py:33 | unreferenced | _render_markdown is never referenced |
| comments | weatherdash | tests/test_app.py:8 | bare_suppression | noqa: E402 |
| comments | weatherdash | tests/test_app.py:9 | bare_suppression | noqa: E402 |
| deadcode | weatherdash | weather/cache.py:42 | unreferenced | allow is never referenced |
