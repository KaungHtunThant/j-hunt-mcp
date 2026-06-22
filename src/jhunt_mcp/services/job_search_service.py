"""Job-discovery business logic: orchestrate sources, dedupe, geo-filter."""

from __future__ import annotations

import asyncio
import logging

from ..models import Job, JobResult, JobSearchQuery
from ..scraping.base import JobSource
from .geo_service import GeoService

logger = logging.getLogger(__name__)


class JobSearchService:
    def __init__(
        self,
        sources: dict[str, JobSource],
        geo: GeoService,
    ) -> None:
        self._sources = sources
        self._geo = geo

    @property
    def source_names(self) -> list[str]:
        return list(self._sources.keys())

    async def search(self, query: JobSearchQuery) -> list[Job]:
        chosen = self._select_sources(query.sources)
        per_source = max(query.max_results, 25)

        async def run(src: JobSource) -> list[JobResult]:
            try:
                return await src.search(
                    query.query, query.location, query.remote, per_source
                )
            except Exception as exc:  # one bad source must not sink the search
                logger.warning("source %s failed: %s", src.name, exc)
                return []

        batches = await asyncio.gather(*(run(s) for s in chosen))
        jobs = self._dedupe(
            Job(**r.model_dump()) for batch in batches for r in batch
        )

        # Spatial filtering: explicit region wins; else location + radius.
        if query.geo_filter is not None:
            jobs = await self._geo.filter_jobs(jobs, query.geo_filter)
        elif query.location and query.radius_km:
            jobs = await self._geo.filter_from_location(
                jobs, query.location, query.radius_km
            )

        return jobs[: query.max_results]

    # -- helpers -----------------------------------------------------------
    def _select_sources(self, names: list[str] | None) -> list[JobSource]:
        if not names:
            return list(self._sources.values())
        return [self._sources[n] for n in names if n in self._sources]

    @staticmethod
    def _dedupe(jobs) -> list[Job]:
        seen_keys: set[tuple[str, str]] = set()
        seen_urls: set[str] = set()
        out: list[Job] = []
        for job in jobs:
            key = (job.source, job.source_job_id)
            if key in seen_keys or (job.url and job.url in seen_urls):
                continue
            seen_keys.add(key)
            if job.url:
                seen_urls.add(job.url)
            out.append(job)
        return out
