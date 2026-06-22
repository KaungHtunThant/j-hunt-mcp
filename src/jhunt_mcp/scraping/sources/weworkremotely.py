"""WeWorkRemotely — public RSS feed (scraping-tolerant)."""

from __future__ import annotations

from datetime import datetime
from email.utils import parsedate_to_datetime
from xml.etree import ElementTree as ET

from ...models import JobResult
from ..base import JobSource

RSS_URL = "https://weworkremotely.com/remote-jobs.rss"


def _hash_id(link: str) -> str:
    # WWR item ids aren't in the feed; derive a stable id from the link.
    tail = link.rstrip("/").rsplit("/", 1)[-1]
    return tail or link


def parse_weworkremotely(xml_text: str) -> list[JobResult]:
    """Parse the WWR RSS feed. Item titles are 'Company: Position'."""
    root = ET.fromstring(xml_text)
    results: list[JobResult] = []
    for item in root.iter("item"):
        title_el = item.findtext("title") or ""
        link = (item.findtext("link") or "").strip()
        if not link:
            continue
        company, _, position = title_el.partition(":")
        if position:
            company, position = company.strip(), position.strip()
        else:
            company, position = None, title_el.strip()
        region = item.findtext("region") or item.findtext("{*}region")
        posted_at: datetime | None = None
        pub = item.findtext("pubDate")
        if pub:
            try:
                posted_at = parsedate_to_datetime(pub)
            except (TypeError, ValueError):
                posted_at = None
        results.append(
            JobResult(
                source="weworkremotely",
                source_job_id=_hash_id(link),
                title=position or title_el,
                company=company,
                location_text=region or "Remote",
                remote=True,
                url=link,
                description=item.findtext("description"),
                posted_at=posted_at,
            )
        )
    return results


def _matches(job: JobResult, query: str) -> bool:
    q = query.lower()
    haystack = " ".join(filter(None, [job.title, job.company, job.description])).lower()
    return q in haystack


class WeWorkRemotelySource(JobSource):
    name = "weworkremotely"

    async def search(
        self,
        query: str,
        location: str | None = None,
        remote: bool | None = None,
        limit: int = 25,
    ) -> list[JobResult]:
        if remote is False:
            return []
        resp = await self._http.get(RSS_URL)
        resp.raise_for_status()
        jobs = parse_weworkremotely(resp.text)
        if query:
            jobs = [j for j in jobs if _matches(j, query)]
        return jobs[:limit]
