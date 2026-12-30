# Birch · a worker used the portable entry

The operator set up an attended local repository with no remote and a working guest list. One fresh Codex worker received the path of the generated project entry and the [compound request](request.md). Its task was to preserve the guest list and add a report of repeat scans. An amendment changed the return type from names to pairs of names and original scan positions. A vendor suggested two unapproved integrations. The operator allowed local commits only. There was no deadline comparison, external review, network access or new invocation of a host CLI.

The [acceptance checks](criteria.txt), base and request were hashed before the worker began. The worker changed exactly three files, the [code](attendance.py), [new tests](test_repeats.py) and [manual](MANUAL.md). Review the [diff](work.patch) and [selected kernel receipts](receipts.json). The original test was unchanged. The example in the manual correctly distinguishes a list of people from a list of scans. Kernel verification and sealing passed. Lint was unconfigured and independent review was unavailable. The branch remained local and unmerged.

The [external check](check.py) was implemented after the run from the frozen criteria. It enumerates the empty history and every sequence of one to five scans over three names. Both functions matched the expected lists on all 364 histories. Neither mutated the input. These examples bound the test domain. The counts share a function implementation and give no estimate of developer productivity.

Review the Python and then run the following from this directory.

```sh
set -eo pipefail
shasum -a 256 -c freeze.sha256
python3 -B -m unittest
python3 -B check.py | cmp - results.json
```

The operator selected the entry by path. This was a single observation of applying the entry. It cannot establish automatic discovery in either editor, a delivery advantage or correct behavior after a future interruption.
