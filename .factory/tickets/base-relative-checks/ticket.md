---
kind: feature
---

The configured test and lint checks are judged against the base. When a configured command
fails on the change, verify runs it again on a clean checkout of base_sha. It fails there
too: the result is `inconclusive`, listed in the verify JSON, never a pass and never a fail.
It passes there: `fail`, a regression. A change test that runs the whole configured suite,
because the runner cannot be aimed at one file, is `inconclusive` when it fails on both
sides. A timeout stays `error`. On the HARD-51 dev set (quality3-r1) the configured test
failed in 25 of 45 factory runs and 17 of those passed the re-grade: the suites were red or
could not run in the sandbox before the change.

lane: full
