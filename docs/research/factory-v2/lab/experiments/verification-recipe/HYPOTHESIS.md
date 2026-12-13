# H16: a prove-once step detects unrunnable check commands

Status: pre-registered 2026-12-10, before any run.

## Theory

A recorded check command is a claim that nothing has tested. The factory treats a command that cannot start the same as a failing test (H13: nonzero base exit counts as failed-on-base). A step that runs the command once on the untouched checkout, and requires that at least one test is collected and executed, would catch an unrunnable command before any verdict depends on it.

## Scope

This tests detection only. Whether a generated recipe yields decisive verdicts needs container trials with a model and is not claimed here.

## Procedure (model-free, in the bench containers)

1. For each repo, take the command `arms.py` CHECKS would record.
2. Prove step: run it on the untouched checkout, with a 10-minute cap.
   - PASS needs exit 0, or a nonzero exit with at least one test reported as run.
   - FLAG for exit 126/127, "missing script", zero tests collected, or an import or collection error before any test runs.
3. Reference label, set by hand before the prove step from repo facts only (runner config files, package.json scripts): **good** if the command is the repo's own runner at the right root, **bad** otherwise. Never use the task's tests.

## Sets

- **Derivation set:** protonmail, NodeBB, openlibrary, ansible, vuls, flipt. The idea came from these, so they show only that the step works where we already know the answer.
- **Fresh set:** at least 4 HARD-51 repos not in the derivation set, chosen by `docker_image` only and fixed here before running. The first HARD-51 task of each repo:
  - `instance_element-hq__element-web-5dfde12c1c1c0b6e48f17e3405468593e39d9492-vnan`
  - `instance_gravitational__teleport-1316e6728a3ee2fc124e2ea0cc6a02044c87a144-v626ec2a48416b10a88641359a169d99e935ff037`
  - `instance_navidrome__navidrome-69e0a266f48bae24a11312e9efbe495a337e4c84`
  - `instance_qutebrowser__qutebrowser-3e21c8214a998cb1058defd15aabb24617a76402-v5fc38aaf22415ab0b70567368332beee7955b367`
  - `instance_tutao__tutanota-f373ac3808deefce8183dad8d16729839cc330c1-v2939aa9f4356f0dc9f523ee5ce19d09e08ab979b`

## Prediction

- Bad configs: the step flags at least 80% of them, on both sets.
- Good configs: the step flags none of them (false positives = 0).

## Falsified if

- any good config is flagged; or
- fewer than 80% of bad configs are flagged on the fresh set; or
- the fresh set has no bad config. Then it is **inconclusive**, not supported.
