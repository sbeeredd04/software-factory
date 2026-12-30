# Folio

A small public library package for Python 3.11 or newer. Use the standard library. Test with `python3 -m unittest`. There is no lint command. No external integrations. Do not change existing tests.

The public module is folio.py. The existing dues and journal functions each accept a list of (branch, ref, amount) tuples. Branch and reference are exact, nonempty string keys. Amount is a signed integer in cents, including zero. Input order is posting order. Duplicates matter. Keep zero totals and preserve all inputs.
