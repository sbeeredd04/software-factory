`get_tags` in catalog.py builds a fresh list from `load_tags` on every call, so the `list(...)` copy in
`tags_for_display` is a wasted allocation on our busiest page. Please drop the copy and sort the
list that `get_tags` returns in place.
