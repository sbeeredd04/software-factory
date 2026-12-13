"""HTTP-facing handlers. URLs use 1-based page numbers: ?page=1 is the first page."""
from pager import paginate

ARTICLES = [f"article-{n}" for n in range(1, 24)]
PAGE_SIZE = 10


def list_articles(page_param):
    page = int(page_param)
    return paginate(ARTICLES, page - 1, PAGE_SIZE)
