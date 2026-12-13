# Changelog

All notable changes to this project are documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this
project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html). One version
number covers the marketplace and every plugin in it.

## [Unreleased]

## [1.0.0] - 2026-12-13

First release of the Software Factory plugin marketplace.

### Added

- `factory` core plugin:
  - Kernel CLI (`factory`), the only writer of project state under `.factory/`, with setup,
    doctor, repair and uninstall, config overrides, the intent record, frozen acceptance
    examples, run records with claims and checked phase changes, risk tiers, and the
    PreToolUse guard, SessionStart status and Stop hooks.
  - One loop from ask to sealed run: `factory begin` opens a run on a fast, full or high
    lane; `factory verify` checks the change against a fair base, reruns every done ticket's
    examples and the tests of mapped features the change can reach; `factory seal` records
    the result and, in a lane, lands it on the integration branch after checking the merged
    tree.
  - `factory next` continues through the backlog: open runs, then frozen tickets, then
    imported backlog tickets, honouring `after:` dependencies.
  - Feature map (`.factory/features.json`, `factory feature`) for regression selection and
    parallel safety.
  - Skills: `start`, `setup`, `intake`, `loop`, `principles`, `stack`, `improve`.
  - Agents: `verifier` (a second read of a judged ticket) and `reviewer` (advisory findings);
    neither has the Write or Edit tool.
- `factory-design` module: `design`, `smell-audit`, `refactor`, `pattern-judgment`,
  `unslop`.
- `factory-ship` module: `check`, which says ship or hold with evidence, and the
  `factory-ship-report` script.
- `factory-bugs` module: `report`, which turns a bug report into a reproducible issue with a
  failing check.
- Eval cases for every skill (not yet run), the skill linter, the doc checks and the
  `scripts/check.sh` gate, run in CI.

[Unreleased]: https://github.com/sbeeredd04/software-factory/compare/v1.0.0...HEAD
[1.0.0]: https://github.com/sbeeredd04/software-factory/releases/tag/v1.0.0
