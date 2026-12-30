# Which part of sstack is worth porting?

An optimized Python dispatcher loads the handler for a recognized command and keeps the complete parser for general help and unfamiliar input. The separate Rust program reads a feature or schedules a group. Both paths include process launch, two Git queries, map parsing and JSON output for these feature commands. The current kernel remains the reference.

## Command latency on one host

| Median milliseconds | Release | Selective Python | Rust prototype |
| --- | ---: | ---: | ---: |
| Read one of 12 | 184.44 | 59.32 | 23.19 |
| Read all 12 | 190.64 | 60.22 | 22.87 |
| Schedule 12 | 181.62 | 59.75 | 22.77 |
| Read one of 204 | 180.61 | 61.05 | 22.29 |
| Read all 204 | 185.89 | 59.65 | 22.99 |
| Schedule 204 | 252.79 | 130.62 | 25.38 |
| Next | 182.13 | 78.18 | — |
| Status | 179.74 | 64.00 | — |
| Improvement brief | 182.52 | 67.34 | — |

We compared fresh processes on a warm filesystem with bytecode writes disabled. Each command had two warmups followed by twelve balanced blocks. We rotated the command order and cycled all available arm orders. All 15 initial comparisons agreed on parsed output, exit status and stderr. The 288 measured launches agreed within each command and block including output bytes. Project file contents outside Git and measured source inputs were unchanged. All six Rust cases met the [initial timing screen](PLAN.md). Scheduling 204 entries saved a median 104.44 ms per pair against selective Python. Rust also changed the glob matcher and the scheduling implementation. This comparison cannot isolate the language.

For each block we summed status, next, a large single read, large scheduling and the improvement brief. The median sum was 989.98 ms for the release and 412.35 ms for selective Python. Substituting Rust only for the two supported commands gives a hypothetical 269.76 ms, assuming free dispatch. This sum omits compilation, developer work, actual development and all interaction between commands. The standalone native build on this host took 2.94 seconds with cached sources, used two direct dependencies and produced a 703,360-byte binary. The prototype excludes linked worktrees and makes no changes to project state.

A separate [whole-ticket pilot](workflow/README.md) includes a real local verification and seal. The two native queries added a median 2.9% paired time saving over selective Python on that workload.

## Why the faster scheduler is still experimental

A separate reader built 200 two-feature maps using ten file declarations, two initial states for the first feature and six concrete files. The two schedulers returned identical bytes for every map. Both recommended running 134 pairs together. In 16 a listed file belonged to both sides. In 38 at least one side had no mapping. Only 80 were known disjoint on this finite set. For example, `src/a*` and `src/*y` can both include `src/a.py`. A conservative simulation admitted 56 pairs, all disjoint on that set. It gave up 24 opportunities under this finite interpretation. Additional files can change that classification.

We also challenged the prototype with 38 deliberately unusual inputs. Five decisions differed, including variants of the same descending character range. For `src/[z-a!].py` and `src/x.py` the release selected one worker and the prototype selected both. The opposite discrepancy also occurred. These are counterexamples to equivalence, with no estimate of production frequency.

Keep the Rust comparison outside the plugin. A replacement needs explicit semantics for incomplete maps, compatible patterns, equivalent state selection and enforcement at write boundaries. Test end-to-end throughput and recovery before a wider migration. Formal verification needs a stated property and an argument or proof harness. The [Kani Rust Verifier](https://model-checking.github.io/kani/) describes how to check assertions under a model. We did not run Kani.

Run `python3 -B docs/paper/research/switchboard/replay.py` to recompute the latency summaries and hypothetical mix from [timings](timings.jsonl). [Bounded pairs](pairs.json) and [edge cases](edges.json) record the separate checks. These are local experimental results against revision 96cafab4. The speed data predate other candidate fixes.


## A second conservative comparison

A standalone Rust experiment admitted 68 of the same 200 assignments. It retained the previous 56 and added 12 with no shared fixture files or missing declarations. All five previously divergent patterns returned unknown. Tests covered 24,025 ordered pairs with 3,906 finite names and independently checked 14,659 reported witnesses. This was a follow-up on the original cases. The compiled guard remains a separate research artifact.

## Why separation is sufficient

Use `allow_files` as an **additional requirement** for every pair involving a proposed task and a busy or already selected task. Preserve the existing dependency and data checks, including read/read. Missing or empty coverage, an empty entry, any opening bracket (including `[z-a!]`), surrounding whitespace, NUL, or a declaration exceeding this probe's 512-byte bound prevents approval. Any unsupported data declaration would also need to block scheduling in a full integration.

For a supported pattern p, its accepted names are the union of two languages.

1. Python `fnmatchcase` with literal Unicode scalars, `?` for one scalar, and `*` for zero or more, including slash and newline. This includes literal equality with p, since each wildcard can consume its own spelling.
2. The literal prefix `p.rstrip('/') + '/'` followed by any string. The prefix retains any wildcard characters literally.

For each of the four language pairings, states are pairs of token positions. A star can advance without consuming input, or consume one character and remain in place. Other tokens consume one permitted character and advance. A joint consuming edge exists exactly when the two token sets share a character. Any common string yields a product walk by interleaving empty steps and synchronizing its characters. Conversely, the consuming labels of any walk to the joint end form a common string. Visiting each reachable state once suffices because future transitions depend only on positions. Exhausting all four searches without reaching a joint end therefore proves disjointness for **every** name in this model. A common file between two unions of declarations would belong to some cross-pair, so testing every cross-pair suffices. Each search costs O((m+1)(n+1)) time and space for token lengths m and n.

This is a statement about declared strings. It assumes complete declarations and consistent path spelling. Symlinks, case folding, normalization, undeclared effects, and races require separate controls. Some witnesses are impossible on a particular filesystem, which can conservatively reduce concurrency. This probe changes no scheduler.
