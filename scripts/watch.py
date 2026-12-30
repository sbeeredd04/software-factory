"""List stable public releases for manual review. Offline unless passed --refresh."""

from __future__ import annotations

import http.client
import json
import re
import sys
from contextlib import closing
from datetime import datetime

GUIDE = "docs/watch/README.md"
CHECKPOINTS = {
    "anthropics/claude-code": ("v2.1.358", "2026-12-24T03:55:01Z"),
    "openai/codex": ("rust-v0.180.0", "2026-12-23T01:47:07Z"),
}
PAGE_SIZE = 20
PAGE_LIMIT = 5
BYTE_LIMIT = 12 * 1024 * 1024
CATEGORIES = {
    "hooks": r"hooks?|pretooluse|posttooluse|sessionstart|stopfailure",
    "skills": r"skills?|plugins?|extensions?|marketplaces?",
    "review": r"reviews?|reviewers?|diffs?|pull requests?",
    "context": r"context|compact(?:ion|ing)?|memory|instructions?|agents\.md|claude\.md",
    "permissions": r"permissions?|sandbox(?:ing)?|approvals?|security|trust",
    "tools": r"tools?|mcp|shell|terminal",
    "agents": r"agents?|sub-?agents?|delegation|parallel|worktrees?",
    "models": r"models?|reasoning|effort|tokens?",
}


def fetch(repo: str, page: int) -> list:
    """Fixed HTTPS destination, no credentials, redirects, cookies or remote pagination links."""
    path = f"/repos/{repo}/releases?per_page={PAGE_SIZE}&page={page}"
    with closing(http.client.HTTPSConnection("api.github.com", timeout=12)) as connection:
        connection.request("GET", path, headers={"Accept": "application/vnd.github+json", "User-Agent": "sstack-watch"})
        response = connection.getresponse()
        if response.status != 200:
            raise http.client.HTTPException()
        raw = response.read(BYTE_LIMIT + 1)
    if len(raw) > BYTE_LIMIT:
        raise ValueError()
    rows = json.loads(raw.decode("utf-8"))
    if not isinstance(rows, list) or len(rows) > PAGE_SIZE:
        raise ValueError()
    return rows


def release(repo: str, tag: str, date: str) -> dict:
    # Never echo remote Markdown, URLs, commands or unvalidated strings.
    if not isinstance(tag, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._+-]{0,127}", tag):
        raise ValueError()
    if not isinstance(date, str) or not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}Z", date):
        raise ValueError()
    datetime.fromisoformat(date.replace("Z", "+00:00"))
    return {"tag": tag, "published_at": date, "url": f"https://github.com/{repo}/releases/tag/{tag}"}


def stable(repo: str, row: dict) -> dict | None:
    if not isinstance(row, dict) or any(type(row.get(k)) is not bool for k in ("draft", "prerelease")):
        raise ValueError()
    if row["draft"] or row["prerelease"]:
        return None
    entry = release(repo, row.get("tag_name"), row.get("published_at"))
    parts = [row.get("name"), row.get("body")]
    if any(part is not None and not isinstance(part, str) for part in parts):
        raise ValueError()
    text = " ".join(part for part in parts if part).lower()
    entry["categories"] = [k for k, pattern in CATEGORIES.items() if re.search(rf"\b(?:{pattern})\b", text)] or ["other"]
    return entry


def scan(repo: str) -> dict:
    tag, since = CHECKPOINTS[repo]
    found = {}
    reached = False
    issue = None
    pages = 0
    for page in range(1, PAGE_LIMIT + 1):
        try:
            rows = fetch(repo, page)
        except (OSError, http.client.HTTPException):
            issue = "request_failed"
            break
        except (ValueError, RecursionError):
            issue = "invalid_response"
            break
        pages += 1
        # Inspect the whole page. Publication dates may differ from listing order.
        for row in rows:
            try:
                entry = stable(repo, row)
            except ValueError:
                issue = "invalid_release"
                continue
            if entry is None:
                continue
            if entry["tag"] == tag:
                reached = entry["published_at"] == since
                if not reached:
                    issue = "checkpoint_changed"
            elif entry["published_at"] > since:
                if entry["tag"] in found:
                    issue = "overlapping_pages"
                found[entry["tag"]] = entry
        if reached or len(rows) < PAGE_SIZE:
            break
    if not reached and not issue:
        issue = "checkpoint_not_found"
    return {
        "pages": pages, "checkpoint_found": reached, "partial": bool(issue), "issue": issue,
        "releases": sorted(found.values(), key=lambda x: (x["published_at"], x["tag"]), reverse=True),
    }


def main(args: list[str]) -> int:
    if args not in ([], ["--refresh"]):
        print(json.dumps({"schema": 1, "usage": "python3 scripts/watch.py [--refresh]", "guide": GUIDE}))
        return 2
    refresh = bool(args)
    sources = {}
    for repo, (tag, date) in CHECKPOINTS.items():
        sources[repo] = {"checkpoint": release(repo, tag, date)}
        if refresh:
            sources[repo].update(scan(repo))
    partial = any(source.get("partial") for source in sources.values())
    print(json.dumps({"schema": 1, "guide": GUIDE, "refresh": refresh, "sources": sources,
                      "status": "offline" if not refresh else "partial" if partial else "checked"}, sort_keys=True))
    return int(partial)


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
