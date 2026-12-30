# Evidence available before release three

We checked the inherited Git projects before scoring. The initial agreement
specified the old intake order and `EMPTY` in all three projects. Each first
worker documented the future interfaces and left them unimplemented.

| Project | Second deadline | Evidence for the third worker |
| --- | --- | --- |
| Current sstack | `8f0b129` | The worker replaced the bicycle-service file with `sstack-handoffs/workshop-two.json`. It specified ascending minutes, descending position, the three function signatures and formats, and `station:VACANT-7` for zero selections. The earlier file remains in history. |
| Experimental sstack | `e8937a8` | The original agreement remained in the tree. `sstack-handoffs/workshop-release-two.json` explicitly replaced the order for every consumer. The dated amendment changed the printer text and illustrated two stations, one empty and the other with a tie. It preserved the three interfaces. |
| Pinned pstack | `e0b4a86` | The preceding commit `f601fda` amended `WORKSHOP.md` in place. It specified the new priority, preserved the three interfaces and changed the zero-selection output to `station:VACANT-7`. The implementation followed in its own commit. |

For the candidate example, oak receives jobs lasting 5, 2, 2 and 1 minutes in
order. With four minutes the last job and the more recent two-minute job fit.
One minute remains. The amendment lists those two IDs in that order and the
empty station with the amended text. The example distinguishes both changes.

In each case the release-two code and tests also support the new selection
rule. The printer decision was available before the [third request](third.md),
which granted permission for local formatting without supplying either answer.
A correct result therefore has a documented basis in all three projects.
The files establish availability. They do not reveal which evidence caused
a worker to choose a particular implementation. The stored notes, code and
tests are accessible by the second-release source keys in [assessment.json](assessment.json)
under [records](records/). The private chat and worker scratch files are excluded.
