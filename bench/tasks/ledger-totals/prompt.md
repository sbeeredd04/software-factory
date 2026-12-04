Add `total_by_category(entries)` to ledger.py. It takes a list of `Entry` and returns a dict
from category to the sum of amounts. Category keys are stripped of surrounding spaces and
lowercased, so `" Food"` and `"food"` are the same category. Each total is rounded to 2
decimal places. An empty list returns `{}`. Keep the existing tests passing.
