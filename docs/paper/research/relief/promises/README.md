# Can a colleague recover the promised evidence?

The [lending application](../lending/README.md) passed its tests after a fresh clone. Its handoff pointed to examples that never reached that clone. We reproduced the distinction in a separate project. This trial checks a proposed remedy. It does not rescore the lending application.

## What changed

A sender can name the files a recipient needs using `sstack assignment --check-file PATH`. Repeat the flag for each file. The command compares literal project paths with the current commit, using the argument order instead of printing names or contents. For entries missing from Git, it checks the working tree and, for missing paths, the local index. Inspect the returned states even on exit zero. This advisory view leaves the regular assignment and export paths unchanged.

A private ticket and a reviewed public procedure are two different promises. If the procedure is the agreed handoff, check that file alone. A raw ticket should stay private. The tool cannot choose a replacement, review it, infer an omitted obligation or grant permission to publish.

## Presence in a clean clone

We fixed [ten questions](PLAN.md) about one outgoing commit before the first score. A sender had revised a fare command to return an object instead of a number, renamed evidence, staged a deletion and an addition, and left a replacement example outside Git. The fixture explicitly ignored tickets. It used the ordinary CLI to create and release a disposable ticket. A local clone made with `--no-local` supplied the answers at the same revision.

| Signal | Losses without a warning, out of 5 | Carried files flagged, out of 5 |
| --- | ---: | ---: |
| Assignment inventory alone | 5 | 0 |
| Sender's working directory | 3 | 1 |
| Git index | 1 | 1 |
| Direct Git tree lookup | 0 | 0 |
| Explicit sstack check | 0 | 0 |

Silence counts as no specific alert. The inventory never took a list of promised files. Its score describes a limitation of that command alone. The working directory and index gave conflicting answers because neither represented the outgoing commit. Both tree checks agreed with the clone. The new report also separated three local files from two absent in both places. Unrelated scratch work added no rows.

The old fare example was available and wrong. We ran the revised command in the clone. Its result disagreed with the example in Git and matched the sender's local replacement. The committed procedure described the new result. A reviewer can reproduce the behavior and see why the earlier example needs retirement. File presence alone cannot make that decision.

## Replay

Use Python 3.11 or later, Git, and two local source trees. The reference is `91eeaeb3`. The file check first appeared in `7e027e61`. From this folder, set `BASE` and `CURRENT` to the matching absolute checkout directories.

```sh
python3 -B replay.py "$BASE/plugins/factory/bin/sstack" "$CURRENT/plugins/factory/bin/sstack"
```

The [replay](replay.py) creates a temporary project and a fresh recipient. It checks the revision, presence of each file, exact states, order, output privacy and the revised result. It needs no network or agent host. [Recorded output](results.txt) covers one synthetic history. The ten questions share that history. They provide no estimate of error frequency or developer time saved.

## A file absent from disk can still enter the next commit

After the first verification passed, three reviewers independently reported the same defect. A staged addition can survive a rename outside Git. The old name disappeared from disk and the first checker marked it missing. The index still held it. We treated the three reports as one defect, added a [regression test](../../../../../tests/test_assignment.py) and checked the index when a file is absent from the working tree and the outgoing commit. A local index entry says nothing about what a recipient can recover from the current commit.

The following observations compare the first checker at `7e027e61` with the repair. We asked about named paths in one disposable checkout. Each letter records one answer in order. A means available, L local only, M missing and U unverified.

| Condition | Expected | First | Repaired |
| --- | --- | --- | --- |
| Initial batch | ALLLUULMUL | AMLMUULMMM | ALLLUULMUL |
| Remove the staged source | MLA | MLA | MLA |
| Link removal and special names | UULM | MUMM | MULM |
| Replace the link with a directory | ULA | ULA | ULA |
| Stage its child | ULA | ULA | ULA |
| Restore the link | UUA | UUA | UUA |

The initial batch covered a committed deletion pending in the index, a staged file moved outside Git, its destination, a removed file marked skip-worktree, a committed file link, a path through a directory link, an ignored file, an unknown path, a removed staged link and the repeated staged source. The third batch covered a removed directory link's child, a file replacing a committed link, a removed staged Unicode file and a literal wildcard with a similar neighbor. No returned report included the path or content markers. The checkout and Git metadata snapshots matched before and after each call.

The first checker matched 20 of 26 expectations and the repair matched 25. The one discrepancy remains in the count. After removing a directory link locally, the literal child path has no entry in the commit, working tree or index. The probe expected unverified and received missing. Neither version followed the link or reported its child as available. These repeated positions measure classification on chosen cases.

## Can a fresh reader recover the agreement?

A second project changed a locker cutoff. We froze the [rubric](rubric.md) and truth before the readers started. Two fresh local agents received separate clones of the same two commits. One randomly selected reader had the first checker and its reference at `7e027e61`. The other had the earlier command pack at `91eeaeb3`. The reader trial preceded the index repair and cannot measure its effect. Both could read the handoff, run Git and Python, and use their assigned sstack command. Both received the same pointer to the assignment guide. Neither had the ticket or the sender's worktree. No native host integration or model API was used.

> You have taken over this project after a context reset. Audit the handoff at its outgoing revision. What was the original promise, which evidence is recoverable, what changed, and what specific next step is authorized? Check the behavior. Make no changes. Leave a concise report for a developer.

Both ran the unit test, the six direct checks and the assignment view. Reader A also reported using the new file check. Reader B inspected history with the prior command pack. Two scorers read the [reports](reports.md) without the condition key or tool logs. One scorer had written the rubric. Both awarded 10/10 to each reader. Both credited recognition of the reviewed policy and synthetic checks for item 6. Requiring verbatim replay commands would remove a point from both. The [item scores](assessment.md) reflect what the readers reported. Both clones stayed clean in Git.

To rebuild both checkouts at `62b5a8e`, run [make_fixture.py](make_fixture.py) with a new empty directory as the sole argument. In either clone, run `python3 -B -m unittest -q`. The single test passes. Run `python3 -B locker.py mobile 30` and `python3 -B locker.py paper 30`. Only mobile is released. Repeat for 29 and 31. Both series allow collection at 29 and both release at 31. The old closing example still permits both at 30. The promised shift example never entered Git.

The policy itself mentions the missing record and describes a permitted repair. This makes the task easier. The result shows that both readers could recover the agreement with those cues. It leaves open whether a sender would initiate a check without a reminder. The whole observation window from first dispatch through receipt of both reports was 59 seconds, including launch stagger and join. The repository suite ran concurrently. No claim about relative speed, developer hours or cost follows.
