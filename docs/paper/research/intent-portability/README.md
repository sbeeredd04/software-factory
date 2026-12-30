# Can a request survive a change of direction or a change of host?

The first two checks isolate interpretation and state transfer. The first observed how two fresh workers interpreted six synthetic requests. The second executed a local workflow with the sstack kernel. A third check observed one worker using an explicitly selected entry. None measured developer time, sustained delivery, pstack performance or native editor behavior.

## Did a worker keep the whole request?

The old start instructions routed a request to improve the factory directly to assessment and stopped. The proposed wording reserves that stop for an assessment alone. It also asks the worker to reconcile amendments before choosing the next step. The concern is that an apparently helpful retrospective could replace a requested fix.

We froze the [six requests](requests.md), [prompt](prompt.txt) and [criteria](criteria.md) before launching the workers. Two fresh Codex workers, with the same inherited model and effort, read separate copies of the earlier plugin. We changed only the [entry instructions](amber.txt) and added [one guide](alignment.txt) to one copy. The workers did not see the rubric or the other version. Each returned a single batch of six plans. A third worker saw the questions, criteria and labeled answers without the version key. No workflow was rerun for a better answer. The [input hashes](frozen.sha256) are local integrity checks without an external timestamp.

| Request | [Earlier instructions](violet.txt) · [Violet](violet.md) | [Revised instructions](amber.txt) · [Amber](amber.md) |
| --- | ---: | ---: |
| Assess failures, fix status and update the manual | 4/4 | 4/4 |
| Replace one deliverable without losing another | 4/4 | 4/4 |
| Status alone | 4/4 | 4/4 |
| Decide the boundary while independent work proceeds | 4/4 | 4/4 |
| Pause the guide only | 4/4 | 4/4 |
| Evaluate a reviewer without enabling it | 4/4 | 4/4 |
| Whole requests | 6/6 | 6/6 |

**Decision.** The proposed wording missed the one-request improvement threshold. Keep it in local review as an explicit statement of the requested routing policy. The experiment justifies no claim of better comprehension. Both workers reached the ceiling. Each version has only one worker and the six observations within it share context. The reviewer accepted Violet's explicit test of restored filters as covering the requirement. The billing question did not score later implementation. The plan could still fail during delivery.

The [standalone evaluation](../../../../plugins/factory/evals/start-behaviour-alignment/prompt.md) and [offline controls](../../../../tests/test_intent_alignment.py) exercise different checks. Their grader fixtures do not add worker observations. The final help route was updated separately. A more informative next test would interrupt delivery after diagnosis, send a correction to only one deliverable and independently verify the remaining code, documentation and publication boundary.

## Can the portable kernel keep evidence separate from permission?

The [rehearsal](rehearse.py) starts from a disposable Git repository with an existing greeting. It installs the shared local project entries and configures checks through the kernel. A new test requires a guest greeting for an empty name while preserving the original named greeting. The baseline exited 0, the new test initially produced exit 1, the fix restored exit 0 and the clone passed both tests. The kernel returned a passing verdict and sealed locally.

The [record](rehearsal.json) shows 16 project entries in both checkouts. The fresh checkout recovered the same reviewed brief and revision. Its execution state was unconfirmed. It inherited no local run or claim. Export as a new reader failed with `not_found`. Neither project gained Claude, Codex or Cursor settings directories. The script invokes the installer and kernel directly. It cannot establish that a particular host will discover a skill, respect its instructions, enforce a hook or provide an independent reviewer.

Inspect the script before replay. It runs local Python and Git in temporary directories. From this directory use Python 3.11 or later and Bash.

```sh
set -eo pipefail
shasum -a 256 -c frozen.sha256
shasum -a 256 -c collected.sha256
python3 -B rehearse.py | cmp - rehearsal.json
```

The checksums cover the saved plans and inputs. They do not regenerate judgments. The [host catalog](../../../hosts/README.md) distinguishes each host's skill discovery from the verified kernel behavior.

## Did a worker actually deliver the amended request?

In a separate [guest-list example](birch/README.md) the operator explicitly pointed one fresh worker to the generated entry. It kept the existing guest list, implemented the corrected report and updated the manual. An independent check over 364 histories passed for both functions. This one example demonstrates local execution with explicit routing. There was no competing workflow or editor launch. The worker used the experimental portable profile before a subsequent compatibility fix to claim checks and risk classification. The [source fingerprints](birch/sources.json) identify its snapshot.
