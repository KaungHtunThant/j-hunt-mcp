"""Hacker News "Who is hiring?" — via the public Algolia HN API."""

from __future__ import annotations

from datetime import datetime, timezone

from selectolax.parser import HTMLParser

from ...models import JobResult
from ..base import JobSource

SEARCH_URL = "https://hn.algolia.com/api/v1/search_by_date"
ITEM_URL = "https://hn.algolia.com/api/v1/items/{id}"
HN_ITEM = "https://news.ycombinator.com/item?id={id}"


def find_latest_thread_id(search_payload: dict) -> str | None:
    """From an Algolia search payload, pick the newest 'Who is hiring?' story."""
    for hit in search_payload.get("hits", []):
        title = (hit.get("title") or "").lower()
        if "who is hiring" in title:
            return str(hit.get("objectID") or hit.get("story_id"))
    return None


def _to_text(html: str | None) -> str:
    if not html:
        return ""
    return HTMLParser(html).text(separator="\n").strip()


def parse_hn_thread(item_payload: dict) -> list[JobResult]:
    """Top-level comments of the thread are individual job postings."""
    results: list[JobResult] = []
    for child in item_payload.get("children", []):
        if child.get("type") != "comment" or not child.get("text"):
            continue
        text = _to_text(child["text"])
        if not text:
            continue
        first_line = next((ln.strip() for ln in text.splitlines() if ln.strip()), text)
        cid = str(child.get("id"))
        posted_at = None
        if child.get("created_at_i"):
            posted_at = datetime.fromtimestamp(child["created_at_i"], tz=timezone.utc)
        results.append(
            JobResult(
                source="hn_hiring",
                source_job_id=cid,
                title=first_line[:140],
                company=child.get("author"),
                location_text="Remote" if "remote" in text.lower() else None,
                remote="remote" in text.lower(),
                url=HN_ITEM.format(id=cid),
                description=text,
                posted_at=posted_at,
            )
        )
    return results


class HackerNewsHiringSource(JobSource):
    name = "hn_hiring"

    async def search(
        self,
        query: str,
        location: str | None = None,
        remote: bool | None = None,
        limit: int = 25,
    ) -> list[JobResult]:
        search = await self._http.get(
            SEARCH_URL,
            params={"tags": "story,author_whoishiring", "query": "who is hiring"},
        )
        search.raise_for_status()
        thread_id = find_latest_thread_id(search.json())
        if not thread_id:
            return []
        item = await self._http.get(ITEM_URL.format(id=thread_id))
        item.raise_for_status()
        jobs = parse_hn_thread(item.json())
        q = query.lower()
        if query:
            jobs = [j for j in jobs if q in (j.description or "").lower()]
        if remote is True:
            jobs = [j for j in jobs if j.remote]
        return jobs[:limit]
