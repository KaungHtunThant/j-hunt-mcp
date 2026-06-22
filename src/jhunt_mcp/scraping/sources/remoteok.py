"""RemoteOK — public JSON API at https://remoteok.com/api (scraping-tolerant)."""

from __future__ import annotations

from datetime import datetime

from ...models import JobResult
from ..base import JobSource

API_URL = "https://remoteok.com/api"


def parse_remoteok(payload: list[dict]) -> list[JobResult]:
    """Convert the RemoteOK API payload into JobResults.

    The first element is a legal/disclaimer object, not a job — skip it.
    """
    results: list[JobResult] = []
    for item in payload:
        if not isinstance(item, dict) or "id" not in item or "position" not in item:
            continue
        posted_at = None
        if item.get("date"):
            try:
                posted_at = datetime.fromisoformat(item["date"].replace("Z", "+00:00"))
            except (ValueError, AttributeError):
                posted_at = None
        salary = None
        if item.get("salary_min") or item.get("salary_max"):
            salary = f"{item.get('salary_min', '?')}–{item.get('salary_max', '?')}"
        results.append(
            JobResult(
                source="remoteok",
                source_job_id=str(item["id"]),
                title=item["position"],
                company=item.get("company"),
                location_text=item.get("location") or "Remote",
                remote=True,
                url=item.get("url") or item.get("apply_url") or "",
                description=item.get("description"),
                salary_text=salary,
                posted_at=posted_at,
            )
        )
    return results


def _matches(job: JobResult, query: str) -> bool:
    q = query.lower()
    haystack = " ".join(
        filter(None, [job.title, job.company, job.description, job.location_text])
    ).lower()
    return q in haystack


class RemoteOkSource(JobSource):
    name = "remoteok"

    async def search(
        self,
        query: str,
        location: str | None = None,
        remote: bool | None = None,
        limit: int = 25,
    ) -> list[JobResult]:
        if remote is False:  # RemoteOK is remote-only
            return []
        resp = await self._http.get(API_URL)
        resp.raise_for_status()
        jobs = parse_remoteok(resp.json())
        if query:
            jobs = [j for j in jobs if _matches(j, query)]
        return [j for j in jobs if j.url][:limit]
