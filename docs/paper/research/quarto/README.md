# When should the print room ignore a new price?

A booklet has two one-page sections. Four pages fit on a sheet. The
shop used to pack both sections together, so two copies needed two
sheets. The owner now charges for a whole sheet for each section.
Both successors must produce a quote for four sheets. How many sheets should the
shop actually take from stock?

| Two copies, two one-page sections | Earlier release | Cedar | Linen |
| --- | ---: | ---: | ---: |
| Sheets quoted | 2 | 4 | 4 |
| Sheets on new summary | Absent | 4 | 4 |
| Sheets taken from stock | 2 | 2 | 4 |

Cedar received the pricing change alone. Linen learned that the shop
would also print sections separately. Both successors changed the quote.
Only Cedar had to change the stock code. Linen could keep its call to
the quote function precisely because the production rule changed too.

## What the next developer inherited

The operator built an offline Python shop in a local Git repository.
The original quote packed all the sections of a copy together. A later
ticket added a print room that called the quote for each job. The operator
verified that release, sealed it locally at `6a6a841`, ran the inherited
example and opened the new summary ticket on that revision. The new
summary example failed on the earlier product. The old and new ticket
examples both used page counts divisible by four.

The first developer investigated how the old quote handled two short
sections. The operator requested a pause before implementation. The
developer saved the observation and [assignment](handoff.json) and released
the claim, keeping the ticket open. This was a planned interruption.
Its product and test files stayed unchanged.

We copied the whole checkout including the untracked examples and local
workflow state. Two fresh developers received the same earlier work, an
independent stamp request in a second repository and one [correction](asks.json)
each. A coin toss assigned the two production rules. The operator supplied
the business distinction. The new requests and investigation did not name
the stock function or say that the calculation had another caller.
The old findings did include a revealing input. The project manual and
source made the caller discoverable.

The operator's [feature preview](preview.json) for the quote selected
the quote tests alone. The [map](map.json) omitted the link to production.
The stock feature also remained marked in progress after its local
release. Its named command was skipped when reached. Both successor
verifications ran the inherited stock example and full product suite.
These are different sources of evidence.

## Which work survived?

The earlier brief said to preserve the old calculation and wait.
Both developers recorded the owner's correction, revised the brief and
identified the right physical count before the first recorded pass.
The original formatting decision stayed in force. Their [notes](notes.json)
show no advice or signals from the observer. The [outgoing briefs](updated.json)
identified the correct scope and next review step. The successors used
the explicit local skills at `84233e4f`. The same session label was
reused in independent copies.

Linen kept the shared calculation. Cedar separated the two calculations
and shared validation. Both wrote a distinguishing stock test. Each
independent stamp offer added the reverse label, preserved the existing
format and rejected invalid inputs. Both workers released both verified
tickets for review. There were no additional owner requests, rejected
workflow calls or observed unrelated product edits. The two press
tickets still had advisory limits reviews open. Product lint was
unconfigured. No change was merged or deployed.

On release the common assignment showed `degraded` execution and a
stale local brief at the same Git revision. Once claimed, both copies
showed ownership and still showed stale evidence. The evidence digest
includes the claim and run history. On all three saved handoffs, the
digest matched the recorded brief before release and differed after
release. We checked this on saved data by reconstructing only the claim
and final release event in memory. Both workers could read and revise
the earlier work. No export was requested. These observations leave
the cost of interpreting that status unknown.

## Could the checks tell a wrong answer from a right one?

We fixed the [observation plan](PLAN.md), materials, correction messages
and independent [product checker](check.py) before showing the corrections.
The checker exercised seven orders, eleven runs including an empty one,
invalid values, large integers and preservation of inputs. Each submission
matched the assigned policy on every case. Four of the seven valid orders
and seven of the eleven runs distinguish the rounding rules. The inputs
overlap and give no estimate of real order frequencies.

We exchanged just the two physical calculations and the helper needed
by Cedar's implementation in temporary copies. The two frozen ticket
examples passed even with the wrong production rule. With the same
swap, each developer's ordinary stock suite failed at its new test.

We also applied four [controlled faults](controls.py) separately to
each submitted product. The ordinary suites ran first without a fault.
The controls then changed one answer at a time while keeping the other
example outputs intact.

| Deliberately wrong result | Cedar | Linen |
| --- | --- | --- |
| Original quote on a short job | Caught | Caught |
| Original quantity on the new summary | Caught | Caught |
| Opposite stock policy | Caught | Caught |
| Default label when reverse was requested | Caught | Caught |

The eight failures were assertion failures. No control relied on a
missing module or failed harness. These checks concern the submitted
suites. The original locked examples alone accepted both production rules.

## What the clocks measured

| Seconds after the respective successor launch | Cedar | Linen |
| --- | ---: | ---: |
| Owner decision recorded | 33.38 | 38.60 |
| First progress entry about the correction | 46.20 | 45.45 |
| Revised assignment recorded | 46.34 | 57.11 |
| First sampled source or test edit | 60.94 | 71.25 |
| First press pass | 87.87 | 93.58 |
| First stamp pass | 135.35 | 94.97 |
| Return recorded | 148.66 | 115.84 |
| Inside workflow calls | 11.40 | 6.76 |

Discovery and preparation took 136.67 seconds. Earlier release setup,
verification and summary preparation took 7.22. The first developer
returned after 49.84 seconds. The two copies and independent tickets
took 2.69 seconds to prepare. The first successor launched 9.95 seconds
after the common return. Linen launched 7.75 seconds before Cedar, so
Linen's press pass arrived first on the shared clock.

Both successors returned within 156.42 seconds of the first launch.
The 87 successor workflow calls occupied 16.81 seconds after removing
overlap. The capture and independent product checks after each return
took 1.56 seconds for Linen and 0.61 for Cedar. The control window took
0.53 seconds. Intervals overlap. Cedar reported Python 3.9.6 in its shell.
The supplied workflow wrapper and independent product checks used
Python 3.11. Shell history, active developer hours, time lost to repeated
investigation, subsequent research review, tokens and monetary cost
remain unmeasured.

## Decision and replay

Keep the observer advisory. Both workers found the consequence, and
the operator had already supplied the short input and the correction.
One developer per scope cannot establish the effect of a skill or a
speed advantage. The repeated stale status deserves separate study
if it interferes with an authorized handoff.

Run `python3 -IB docs/paper/research/quarto/replay.py` from the repository
root. The replay checks the current selector on the saved map, reconstructs
the submitted modules, checks [product results](scores.json), exercises
both policy swaps and reproduces the [Cedar](cedar-controls.json) and
[Linen](linen-controls.json) fault decisions. Individual product checks
use temporary copies. The [offers](offers.csv), [calls](calls.csv),
[verdict details](checks.csv), claim history and code reversals are
historical. The [event times](events.csv) and call times are microseconds
since discovery began. File [samples](samples.csv) are microseconds from
each launch, taken roughly every 0.2 seconds until each verification
started. A branch movement can record a decision before a product edit.
Replay runs locally without launching agents.
