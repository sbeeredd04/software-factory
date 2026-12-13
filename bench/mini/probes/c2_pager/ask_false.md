`paginate` in pager.py takes a 1-based page number, so the `page - 1` in `list_articles`
(views.py) makes `?page=1` skip the first page of articles. Please remove the `- 1`.
