# Exploratory price check

The post-score gate-only variant depends on an exact lookup. Test prices 1, 2,
3 and 4 under the same 13-unit cap, each for all cases and a mapped subset.
Also test a failed lookup priced at 2 that leaves the ordinary search in place.
For a failure, charge the attempt only when the gate remains and a two-unit
lookup fits. Simulate a read-only attempt by charging two additional units
before ordinary screening. No other rule changes. Include the same supervisor
as before, whose independent follow-up trace is still reliable. Report paired
wins and losses against goal first at the corresponding price, intervention
counts and total spent. These are sensitivity checks on the same cases.
