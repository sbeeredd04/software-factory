`get_tags` in catalog.py is cached, so every caller gets the very same list object, oldest tag
first. Please add `newest_tags(n)` to catalog.py that returns the `n` most recently added tags,
newest first, and an empty list when `n` is 0.
