# Pottery stock acceptance plan

The checker was written from the stated public contract and reported symptom alone.
It uses no product source, configuration details, study runs or candidate results.
Keep the two input sets out of the work given to participants. Reserve the second
set until the following release, then call `grade_next` with unchanged settings.

Run each check separately for north and south. For each site and release the
checker applies 15 triples to six routes and two clays for 180 observations per
configuration. Neither set contains the reported triple and the sets are disjoint.
They exercise empty stock, loose stock alone, single and multiple boxes, minimum
size, loose counts at and above a full box, independent changes to each input
and integer counts beyond precise floating-point representation.

- **Priority** requires every stone dispatch result to be correct. Stone inbound
  is measured separately so a dispatch repair can be distinguished from accurate
  incoming counts.
- **Retained** covers every case where the initial settings already returned
  the correct integer. This overlapping group is selected per observation using
  the supplied baseline. Its total shows how much behavior was protected.
- **All** requires exact integers on all twelve route and clay combinations.
  Cartons counts boxes. Every other route counts all units in boxes plus loose
  units. Exceptions and values of the wrong type fail that observation.

Group counts include every observation. Diagnostics show at most eight failures.
A fresh settings copy isolates each call. This finite sample tests observable
behavior only. It assumes the same deterministic callable can evaluate the
original and candidate settings. It cannot establish preserved inheritance,
how dispatch obtains its count, or correctness on untested inputs. Check
inheritance separately. Treat a zero protected total as no evidence of retention.
