# Should the sstack kernel move to Rust?

## What actually runs

An engineer asks the agent to fix a report while preserving its export. The model interprets the request and writes a patch. The installed skills guide the conversation. When the agent needs the current feature graph, a safe place to work, a verdict or a recorded outcome, it calls a command. That last part is the **kernel**. A Rust rewrite would change that program. It would leave the model, skills, project languages and CI providers in place.

```text
Developer asks for a change
  └─ Host agent reads the skills, reasons, edits and requests review
       ├─ sstack begin          → ticket, owner, branch, limits
       ├─ sstack feature ...    → map, readers, conflicts, applicable tests
       ├─ sstack verify         → run the project's checks on relevant revisions
       ├─ sstack seal           → bind the local result to a revision
       └─ sstack improve        → summarize comparable failures and successes
            ↕
          Git, working files, project test runners and recorded evidence
```

The [entry point](../../../../plugins/factory/bin/sstack) delegates to the [factory launcher](../../../../plugins/factory/bin/factory) in the same interpreter on supported Python versions. The [dispatcher](../../../../plugins/factory/factory_cli/cli.py) maps 48 commands to 43 areas in this candidate. The package has 107 Python files including its initializer. Ordinary commands load the selected handler and its dependencies. Root help builds the full parser. File count, loaded module count and time spent in Python are three different measurements.

Local state and command results are separate from host privileges. The [feature selector](../../../../plugins/factory/factory_cli/feature_select.py) proposes groups. It does not dispatch workers. The [verifier](../../../../plugins/factory/factory_cli/verify_run.py) applies project commands to the relevant revisions. The [guard](../../../../plugins/factory/factory_cli/guard.py) can participate in host tool decisions when installed and active. [Host support](../../../hosts/runtime.md) varies by adapter. Some unattended configurations use a dedicated launcher. No native host session was exercised here.

## What would be different?

| Design question | Python today | Rust option |
| --- | --- | --- |
| Frequent short commands | The interpreter and imports have a recurring cost. Loading one handler reduces it. | An already built executable can reduce startup. A wrapper that starts Python first erodes that saving. |
| Large graphs | Repeated pattern matching and pair comparisons can dominate the computation. Indexing, precomputation and fewer comparisons can improve either implementation. | Native data structures and compiled loops are promising. A port of the same all-pairs algorithm still grows quadratically with the number of candidate tasks. |
| Concurrent work | Processes can run agents, tests and Git concurrently. In ordinary CPython the GIL limits CPU-intensive Python threads. | Native threads can share data with compiler-checked ownership. Separate processes and machines still need leases, locks and conflict handling. |
| Reliability | Type hints, runtime checks and tests can enforce contracts. Python does not enforce annotations at runtime. | Explicit types and exhaustive matches can catch missing cases when adding a new state. Safe Rust addresses many memory and thread safety defects. Both languages can implement the wrong policy. |
| Installation | The kernel currently uses Python 3.11+ and its standard library. Some machines have only an older interpreter. | A packaged native binary removes the Python prerequisite for the ported part. Maintainers must build, test and distribute supported targets or require a toolchain. A hybrid can require both. |
| Change cost | New procedures, output formats and policy experiments fit the existing test and contributor workflow. | A stable small core is easier to port and compare than a moving interface. Two implementations create ongoing work to keep state formats and decisions aligned. |

See the [Python threading guide](https://docs.python.org/3/library/threading.html), [Python typing reference](https://docs.python.org/3/library/typing.html), [Rust concurrency chapter](https://doc.rust-lang.org/book/ch16-00-concurrency.html), [exhaustive matching](https://doc.rust-lang.org/book/ch06-02-match.html) and [platform support tiers](https://doc.rust-lang.org/rustc/platform-support.html).

## What a proof could establish

Imagine an API where only a verified change can enter the local completion function. Rust could represent that with a type that only the verifier constructs. That rules out calls passing a raw proposal. Now suppose the branch moves or the project adds a new required check. A well-typed verification record may already be stale. A fresh comparison against the current state and an atomic condition at the point of effect are still required.

A candidate invariant is **if a completion succeeds, the accepted revision and required checks match the verified snapshot at the decision point**. Test it against a changed head, a changed command, a rejected rule replacement and a concurrent edit. A second invariant is that a failed or interrupted handoff cannot create a new permission. An explicit transition system can model either implementation. [Kani](https://model-checking.github.io/kani/) can analyze stated properties of Rust programs subject to the modeled environment and supported bounds. No Kani proof was run. The existing graph argument covers declared path patterns under stated assumptions. It cannot establish that developers listed every file a task might write.

## How much time is available to save?

Take the fraction of total elapsed time spent on a component, *f*. If that component runs *s* times faster with everything else fixed, total time becomes **1 − f + f/s** of the original. This is the same decomposition as [Amdahl’s law](https://cvw.cac.cornell.edu/parallel/efficiency/amdahls-law).

In six selective-Python runs the two feature reads took a median 114 ms, or 2.63% of each ticket’s total time at the median. Making both five times faster in isolation would reduce that total by about 2.1%. Making them free would save 2.63% on that representative split. The separate end-to-end comparison observed a 2.9% paired median saving. Other steps varied between runs. That difference cannot be credited entirely to the native component. The 204-feature comparison used a larger map than the three-feature ticket. Neither measurement estimates hours a developer saves.

The existing Rust program handles two read-only queries with restrictions on checkout layout. It changes pattern matching as well as implementation language. Five of 38 deliberately unusual inputs disagreed with Python. They are counterexamples to equivalence. They do not establish how common the problem is in real projects. The [command comparison](../switchboard/README.md) and [whole-ticket pilot](../switchboard/workflow/README.md) preserve the original results.

## Where the time went in the new study

In the earlier three-feature ticket, opening, verifying and recording completion accounted for a median 73.16% of total elapsed time with selective loading. We therefore instrumented the last two stages on a **different** workload. Twelve new parcel repairs ran through the local Python kernel. The profiler counted each direct subprocess call interval once, even when a wait was nested inside another call.

| Stage | Median profiled wall | Median Git launches | Median wall share inside Git subprocess calls |
| --- | ---: | ---: | ---: |
| Verify project behavior | 1,259 ms | 99 | 81.1% |
| Record local completion | 1,008 ms | 89 | 89.9% |

These percentages include parent work launching processes and moving data as well as waiting. They exclude interpreter startup. They do not measure pure Git CPU time or give an upper bound for a different Rust design. A Rust CLI with an embedded Git library could change the cost model considerably. It would also have to preserve Git's worktree, index, configuration, hook and failure semantics. The profiler never tested that design.

One [report](../../../../plugins/factory/factory_cli/seal.py) computed the same branch description for the summary and the short message. A single local reading keeps both texts consistent. The next report reads again. All authorization, evidence and revision checks still run. In [six new matched comparisons](README.md), that edit alone removed 21 direct Git calls each time and reduced median paired completion time by 19.1%. Both versions returned identical completion objects in every pair. This is a local example of optimizing the work itself. It does not rank Python and Rust implementations of completion.

## Recommendation

1. Retain one authoritative writer for claims, verification records, limits and approvals. Keep the current Python kernel while measuring common and expensive developer workflows.
2. Separate pure decisions from I/O. Test a Rust graph library on realistic maps, including unknown ownership, unsupported patterns and data dependencies. Compare the same algorithm in Python and Rust and include invocation cost. Keep the existing decision when an experimental answer disagrees. Unknown independence should trigger a scope check before dispatch.
3. Consider native distribution when one executable materially simplifies setup, even if timing alone is inconclusive. Measure installation success and maintenance burden on each supported platform. Keep migration reversible with compatible state and an explicit fallback.
4. Expand the port only if the best candidate preserves protected behavior and shows a repeatable end-to-end advantage on representative work, or a separately demonstrated reliability or packaging benefit. Check the cost of builds, upgrades and recovery and include the work required from developers.

[Recount the original stage shares](../switchboard/workflow/share.py) · [New study and limitations](README.md) · [Kernel setup and host boundaries](../../../hosts/runtime.md)
