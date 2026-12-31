# Feature reads and pull request handoffs

Run `python3 replay.py` here with Python 3.11 or newer. It checks the recorded orders
and recounts totals, medians and paired ratios from four trimmed files. It does not
launch the original builds. These local synthetic trials measure commands and report
contents. They cannot estimate development throughput, model cost or human comprehension.

## Reading the measurements

Each timing row covers one case. In each `ns` block the letters give execution order
and the integers give elapsed nanoseconds in that order. Times below are medians in
milliseconds. Each speedup is the median of **within-block ratios**. Dividing the
displayed medians can give a different result.

The runs used macOS arm64, Python 3.11.15, fresh subprocesses, shared machine load
and normal filesystem caching. Project setup and map writes were outside the timer.
The harness compared results before reducing each case to one map digest, one
result digest and the recorded byte counts. Replay checks the condensed records.
Independent verification of equality would require the original responses.

## Which paths can be checked together?

The two `feature parallel` studies timed startup, routing, computation and captured
output. Each project had one warmup block. Each timed block required identical
successful stdout, empty stderr and unchanged local state. Scoped maps give one
feature in four a directory-specific wildcard and the other three literal paths in
that directory. This layout favors eliminating irrelevant comparisons.

* [Python change](python.jsonl) compares the prior matcher (A) with prefix filtering
  (B) on seven projects with coverage notices enabled, three pairs per order.
  All 42 pairs matched. At 2,048 scoped entries the median fell from 1,338.68 to
  102.04 ms (13.17×). At 512 it fell from 146.90 to 74.91 ms (1.97×). On 2,048
  distinct literal paths the paired ratio was 1.00×. Broad patterns can still
  require comparing every pair.
* [Earlier prototype](prototype.jsonl) contains the 11 parallel cases, eight blocks
  each in four balanced orders repeated twice. P is the existing Python reader,
  F an exploratory Python filter, R the first Rust reader and I indexed Rust.
  On 512 scoped entries the medians were 140.98, 68.29, 38.75 and 32.76 ms
  respectively. The 4.31× P/I ratio narrowed to 2.11× for F/I. Both Rust readers
  fell back to Python on bracket syntax and the 2,049-entry map, including wrapper
  and fallback overhead. On the bracket case indexed Rust took 91.74 ms against
  58.11 ms for direct Python. All 88 blocks matched on the earlier output contract,
  which lacked coverage notices. The Rust results do not establish a drop-in
  replacement or isolate a language effect.

## How much of the map should a caller ask for?

[Selected reads](reads.jsonl) compare serial single-ID calls (S), a full
`feature show` with caller-side selection (W), and one `feature show ID ...` (I).
Each map used nested samples of 1, 8 and 24 fixed IDs. Each case ran in all six
method orders. Timing includes JSON decoding and producing the same keyed result.
All 162 requests across 702 processes matched the selected fields and preserved
the map. The digest here covers that result, since stdout formats differ.

For 24 of 2,048 entries, S, W and I took 1,446.62, 76.83 and 60.25 ms and emitted
10,891, 966,033 and 11,346 bytes respectively. Multi-ID calls beat serial requests
in 36/36 pairs and full reads in 5/12, 11/12 and 12/12 pairs on 32, 256 and
2,048 entries. The reader still validates the whole map. Full output includes a
project path, so its size can vary by location.

## Can a successor tell who acts next?

[Handoff records](handoff.jsonl) reconstruct two known histories from a local
test with a simulated remote and fixed clock. One ticket began waiting for a job,
the other at a local merge approval boundary. Each had 13 dependent observations.
The rubric was fixed before repetition. The earlier baseline score was known.

One `status --work` read had to identify the goal, pull request, current condition,
responsible role, specific next step, any local authority hold and correct selection.
The assessment used the full nested response and accepted equivalent wording.
For example, a review correction and an open thread count as the same kind of
rework. A green check alone never grants permission. A failed refresh after green
must request a new check. The retained fields let readers inspect those actions.
A null reason records an absent remote explanation, even when the original report
mentioned a local hold. Replay checks categories and selection, leaving the
semantic judgment of the next step to the reader.

Complete answers rose from 8 to 13 for the pending job and from 0 to 13 for the
authority hold. Selection stayed correct on all 26. Total full stdout grew from
38,408 to 43,440 bytes (+13.10%). These observations describe two scripts with
known inputs. They give no estimate of how often developers encounter the problem.

## What did a declared edge catch?

Two small shipping projects declared that the packer wrote a box count and the carrier read it. The request was to return zero boxes for negative input. A defective implementation divided by four and rounded down, the repair rounded up before clamping negative counts to zero. Both passed direct checks on 4, 8 and negative 8 units. The carrier multiplied the count by 500 cents. Its check on five units expected 1,000 cents and detected 500 cents on the defective version. The verifier reran the downstream check on the base, where it passed.

The repaired implementation reached integration in the project with a changed test named `test_packs.py`. In a separate project the same test body ran as `check_packs.py` but was not recognized as a changed test. The required failing case on the original program remained unproved. Configuration order differed as well. Both commands returned exit code zero. Only the first returned a passing verdict. Read the recorded verdict when integrating the CLI. This demonstration used a known edge and hand-written code. It does not compare agent workflows or prove map completeness.

The separate [lending desk comparison](lending/README.md) used actual agent sessions and a different task.
