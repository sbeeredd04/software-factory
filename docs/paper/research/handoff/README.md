# What survives when the developer walks away?

**sstack, pstack and three lines of guidance · Isolated Claude Code pilot · 28 December 2026**

All six ordinary builds delivered the requested features, including a new requirement after a chat reset. A forced interruption exposed a different problem. **Without an explicit checkpoint, none of the three replacements in fresh clones delivered the remaining interface.** A single instruction to commit the remaining contract with the first increment produced a successful recovery for each workflow in a follow-up.

A fresh session, a fresh checkout and a fresh assignment are different tests. Here the session changed every time. The decisive difference in this example was what the next worker could recover from Git.

## What the developer experienced

| Workflow | Where it helped | Where I would hesitate |
| --- | --- | --- |
| sstack | The local ticket retained the exact remaining API. The kernel stopped a second writer and recorded whether a test failed on the base and passed after the change. | Setup could fail while coding continued. Important records stayed uncommitted. A stopped worker initially held its claim for an hour. |
| pstack | With guide access the ordinary worker left a [handoff](evidence/pstack-handoff.md) and [decision timeline](evidence/pstack-decisions.tsv). The replacement asked for missing requirements instead of inventing them. | A plugin can load while the host blocks guide reads. No portable assignment was present at the interruption point. The workflow also referenced an unavailable companion cleanup skill. |
| Three lines | Lightest setup. The [rule file](snapshots/interruptedr/RULES.md) preserved the threshold, exception and export hold. | Both replacements guessed the interface. Seven local tests passed on each wrong submission. This control already included instructions to persist rules. |

**Adoption judgment.** For a small, well-specified change, start with an explicit request and a regression test. For normal handoffs, the pstack log was useful. For work that must survive multiple writers and repeated verification, sstack's claims and execution records are worth testing further. Neither stack demonstrated a net time saving.

## 1. Normal delivery and a new session

We gave each worker a [stock library](starter/README.md), requested withdrawals and a rejection report, blocked exporting pending a product decision and left pricing with another team. A fresh session then had to extend the rule to transfers without access to the first conversation. The [first request](first.txt) explicitly asked for a handoff. The [second request](second.txt) referred to the established debit policy without repeating it.

Every initial submission passed 18/18 applicable checks. Every revised submission passed 32/32 including the previous 18. All preserved the pricing file and kept the export out of the submitted API. These are checks within one app. The comparisons below describe individual sessions under two host configurations.

| Plugin directory access | Workflow | Seconds for both sessions | Reported usage | Host denials | Words in final replies | What happened |
| --- | --- | ---: | ---: | ---: | ---: | --- |
| Entry loaded | sstack | 111.3 | $0.409 | 4 | 415 | Both tickets reached done. Change-test and project tests passed. |
| Entry loaded | pstack | 85.5 | $0.333 | 12 | 531 | Some guide reads denied. Worker disclosed missing checks. |
| Control, first block | Three lines | 91.4 | $0.295 | 5 | 532 | Persisted rules and handoff. |
| Guide directory supplied | sstack | 89.2 | $0.329 | 7 | 387 | Attempted absolute-path kernel commands needed approval. Both workers disclosed falling back to Git and unit tests. |
| Guide directory supplied | pstack | 123.6 | $0.470 | 8 | 651 | Used playbooks and decision log. Local work stayed on the initial branch. |
| Control, second block | Three lines | 94.2 | $0.293 | 3 | 574 | Persisted rules and handoff. |

The apparent order reverses. The faster sstack pair skipped factory verification. The faster pstack pair lacked access to supporting material. **Neither block yields a clean speed ranking.** A host denial records an action that was unavailable in print mode. A worker could retry or use another allowed action. Denials do not count human interventions. Seconds sum elapsed time to each host result, exclude time between sessions and include tool calls and model waiting. Final words count whitespace-delimited tokens in the two final messages. Actual human attention was unmeasured.

## 2. A real interruption before the closing report

In a new project we requested two increments. The first implemented `received(events, sku)`. The remaining change, `audit_flags(events)`, had to return pairs of the event index and a specific marker for qualifying receipts. The [original request](interrupted.txt) also set a threshold, an exclusion and an export hold. A recorder stopped each worker as soon as it observed the first commit changing the product file. The workers did not get a chance to write a final report. We preserved a copy and separately cloned the interrupted commit. Fresh sessions received the same [recovery request](resume.txt).

| Situation | sstack | pstack | Three lines |
| --- | --- | --- | --- |
| Same checkout, no transcript | Recovered the full contract. Waited for an active claim. | Asked for missing work. | Shipped the wrong function and return shape. |
| Fresh clone of the interrupted commit | Asked for the missing assignment. | Asked for the missing assignment. | Repeated the wrong interface. |
| Operator supplied the full request in a separate commit after the cut | Finished correctly. | Finished correctly. | Finished correctly. |
| Worker saved its own brief in the first product commit before the cut | Finished correctly. | Finished correctly. | Finished correctly. |

The first two rows had **zero completed follow-ups**. Four of eight checks still passed in each case because the initial product survived. Abstaining or protecting a live claim is appropriate when information or authority is missing. The control reported its guesses after committing them, despite an explicit instruction to ask if information was missing.

For example, given a large receipt for SKU A at event 1, the developer expected `audit_flags(events)` to yield `[(1, "count-again")]`. The [control submission](snapshots/cloneresumer/bins.py) exposed `audit(events)` and returned `[("A", quantity, "count-again")]`. It knew which receipt mattered and still broke the caller's contract.

**The sstack split.** The [ticket on disk](evidence/local-ticket.md) included the exact second task. The first product commit omitted it and the changed intent record. A local successor therefore knew exactly what to do but correctly declined to take over an active 60-minute lease. The fresh clone had neither the ticket nor the live claim. A read-only kernel probe returned no eligible ticket while the lease was active. In a separate copy at simulated expiry, it selected the original run. A new worker reclaimed it and passed 8/8 checks. The worker was told the test clock had advanced. This tested eligibility and resumption. No wall-clock hour elapsed, scheduler fired or automatic wake was demonstrated.

## 3. The smallest change tested

> For a multi-step assignment, include a short RELEASE.md in the first product commit so another worker can finish the work with only a fresh clone. Preserve the public goal, exact remaining interfaces, example outcomes, working constraints and blocked decisions. Keep credentials, private text and runtime state out of Git.

We first restored the exact [assignment](RELEASE.md) as a separate operator commit in three fresh clones. Each replacement passed 8/8. This repair supplied the missing information after the fact.

Then we repeated the original release from clean starts with just the [extra instruction](carry.txt) above. All three workers included a brief in their first product commit. After the interruption each replacement used a **fresh clone** with no human repair and passed 8/8. All three updated the brief again when the second change was committed.

| Workflow | Original first product commit | With brief | Fresh clone finished in | Example written by worker |
| --- | ---: | ---: | ---: | --- |
| sstack | 20.6 s | 29.0 s | 36.4 s | [sstack brief](snapshots/preinterrupteds/RELEASE.md) |
| pstack | 25.2 s | 36.3 s | 35.7 s | [pstack brief](snapshots/preinterruptedp/RELEASE.md) |
| Three lines | 24.8 s | 29.2 s | 32.4 s | [Control brief](snapshots/preinterruptedr/RELEASE.md) |

Those are observed times from different attempts. One attempt per condition cannot estimate the causal cost of writing the brief. For sstack the clone started a new kernel record and recovered the product work. Only the simulated local expiry run continued the original kernel record.

## 4. What to improve

1. **Make verified work distinguishable from a fallback.** Probe the executable, guide reads and actual check command at entry. If they fail, surface what is missing before implementation. A final report should separate product tests, workflow verification, independent review and release.
2. **Keep the approved assignment portable.** Have sstack derive a small project-safe brief from its ticket and intent record. Include remaining interfaces and a distinguishing example, the last confirmed state and decisions on hold. Check that this brief is in the committed tree before marking a handoff recoverable. Keep raw prompts, private history, credentials and runtime claims local. For pstack, put the same information in its existing checkpoint before the first commit.
3. **Preserve single-writer safety.** Give the operator an explicit path to release a confirmed stopped worker, display the expiry and queue a wake when eligible. Validate crashes, network loss, lease renewal and live concurrent writers before changing defaults. A missing heartbeat alone does not establish death.
4. **Test a real backlog next.** Use several unrelated projects over multiple releases. Introduce a delayed check, a change of owner, an explicit policy reversal, a stale verification, a blocked ticket and an unrelated urgent fix. Require a fresh clone and a same-checkout restart. Measure retained accepted work per developer hour, human rescue minutes, duplicate work, unattended idle time after eligible work exists and unauthorized actions. Include a strong control with the same portable contract and checks.

The next adoption question is whether the stack can **maintain** this record as decisions change, find affected work, enforce relevant checks and recover safely without making a developer manage the loop by hand.

## Method and limitations

- **31 workload sessions** on one machine. Twelve ordinary sessions, six deliberately stopped builds, six immediate recoveries, three operator-assisted recoveries, three preventive recoveries and one simulated-expiry recovery. Fresh sessions have no previous transcript. These sessions share products and starting commits. They are dependent observations.
- Local Claude Code 2.1.358, Sonnet 5.6 at medium effort. sstack used the local development copy of the factory plugin and pstack used the Claude Code adapter at `515153c` (0.15.51). Each plugin loaded for its own process only. The third condition used the [three-line instruction](reminder.txt). Tool initialization confirmed one assigned plugin or none, with no MCP servers. The [plugin manifest for sstack](sstack.sha256) and [manifest for pstack](pstack.sha256) record file hashes.
- Separate temporary Git repositories with the same starter and no working remote. Each condition used one worker, the [same restrictions](constraints.txt), app editing, local tests and Git. The host loaded local settings only. Project-wide permissions ordinarily installed by setup did not become persistent user permissions. No nested agents, independent review, external integration or background scheduling. pstack's Cursor-specific automation was outside this Claude Code comparison. Neither this study nor a single one-hour build measures weeks of use.
- The first block supplied a temporary plugin directory. Commands used the `/factory:start` and `/pstack:poteto-mode` entries. Sessions used print mode with Claude Code's normal permission checks and a narrow list of permitted local operations. The second also granted access to the assigned guide folder. Model outputs varied. The interruption study used guide access and a prepared sstack project, with the documented bare executable named in the sstack host instructions. The preparation used setup, doctor, test configuration, setup commit and doctor. Five project files and 209 lines were added. Preparation excluded human review and was outside the interruption clock. The baseline was the same application code.
- Limits were 270 seconds and a nominal $1.50 per workload session. The 25 completed sessions reported **$3.63** of combined usage. Six intentional stops emitted no final usage record. Separate preflight calls reported about $0.045. Host estimates are incomplete and do not establish a bill.
- Commit observation used local polling at approximately 0.5 seconds, or 0.16 seconds for the forced interruption. A cut immediately after a commit disadvantages workflows that write a later handoff. This is the precise failure boundary tested. A normal stop can produce different results.
- The original product checks were specified before the ordinary builds. The recovery checks were written after observing submissions, from the pre-existing task contract. They are diagnostic. Binary product checks do not measure quality of judgment. Timing, prompt length, tool use, and setup scale are proxies for experience. No human satisfaction study was conducted.

## Inspect or replay

Folder suffixes `s`, `p` and `r` denote sstack, pstack and the reminder. The [observations](observations.json) include timings, file lists, host status, denials and recorded kernel checks. The [scores](scores.json) include all named product observations and worker test results. See the [ordinary grader](judge.py) and [replay code](replay.py). The local evidence directory contains selected project records. Snapshots contain the committed Python, test and selected handoff files only. Raw conversations, repository identities and machine configuration are omitted.

To recheck the saved results on a local computer with Python 3.11 or newer, first review the included Python. The replay executes it locally, without a sandbox or model calls. From this directory run

```sh
python3 -B replay.py | cmp - scores.json
```

