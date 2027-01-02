# Three milestones for a clear request

[Manuscript](../../README.md)

Six coding agents worked in three pairs, one worker per condition per project. Each pair received identical local copies of a working application, the same request and the same sstack commands. Only the specified guidance differed. Independent reviewers accepted all six local branches. No comparison here used pstack or measured human labor.

## Timing observations

Seconds from the first observed shell action. **Priority** is the first snapshot that passes the urgent behavior and its protections. **Full** adds all remaining outputs. **Commit** is the later of a passing verification and the first observation of the matching commit with full behavior. Sampling intervals were under 0.22 seconds. The extra digits support subtraction across columns.

| Application | Start guidance | Priority | Full | Commit | sstack calls |
| --- | --- | ---: | ---: | ---: | ---: |
| Duplex printing | Existing | 44.074 | 44.074 | 51.344 | 12 |
| Duplex printing | Link to example instructions | 32.138 | 32.138 | 40.233 | 5 |
| Seat labels | Existing | 14.966 | 14.966 | 25.290 | 2 |
| Seat labels | Same link | 24.963 | 24.963 | 32.430 | 5 |
| Parcel charges | Existing | 57.708 | 62.902 | 74.483 | 5 |
| Parcel charges | Reuse suggestion | 48.676 | 72.923 | 87.198 | 13 |

* **Printing and transfer.** Both printing fixes restored the last sheet and preserved one-sided counts. Both passed four project tests and detected two injected faults. The link preceded an 11.111 second gain at commit. On seat labels both solutions retained trailing zeros, passed 238 priority and 5,876 protected inputs and caught three faults each. Neither requested help. Only the worker with the link froze an example. The link missed the transfer criteria of two fewer help requests and a five-second gain on protected behavior. Its commit arrived 7.140 seconds later, beyond the five-second allowance.
* **Parcels.** Both workers had to freeze an example and supply tests in the project. Each passed 45 priority, 34 protection and 75 export observations, including overlapping inputs. In fresh checkouts the 11 and 12 ordinary tests respectively caught both pricing faults. Of 11 distinct assertion expressions per frozen example, four matched the committed suite under existing guidance and six under the suggestion. Matching syntax cannot establish how an author worked. Subtracting the existing times from the suggestion times gives −9.032 seconds at priority and +12.715 seconds at commit. We required a gain of at least five seconds at commit and left the guidance unchanged.

The link launched first in printing, second in seating. The suggestion launched first in parcels. Dispatch stagger was 9.379, 9.177 and 9.320 seconds respectively. Elapsed time from first dispatch through both collections was 80.993, 58.232 and 107.197 seconds. The parcel launcher also spent 10.65 seconds resolving a name collision before either dispatch. These clocks exclude fixture design, setup and independent review. Different workers, differing proof work and shared machine load limit causal interpretation.

## What did the next checkout catch?

A separate scripted replay used two Python projects. Within each pair, only the regression file's location changed. Its bytes, the implementation, the existing test and the frozen example lock were identical. All four local verifications passed. In each fresh checkout we restored the faulty implementation while retaining its public interface, ran the ordinary command, then targeted the new test directly.

| Runner and selection | Fault restored | Ordinary suite with test in `app/` | Ordinary suite with test in `tests/` | Direct test at either location |
| --- | --- | --- | --- | --- |
| `unittest discover -s tests` | Zero extra hours at 41 hours worked | Missed | Caught | Caught |
| `pytest tests` | Valley instead of ridge at 800 meters | Missed | Caught | Caught |

For both runners, ordinary discovery exercised one test with the regression outside its selected directory and two inside. Direct failures were assertion failures. Restoring the fix returned all suites to green. The verification summaries were identical within a pair, although the detailed commands and counts differed. Other discovery rules and imports may change which tests run.
