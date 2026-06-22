"""Persistence for saved jobs."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Engine, select

from ..models import Job, JobResult
from .tables import jobs


def _row_to_job(row: dict) -> Job:
    data = dict(row)
    lat, lng = data.pop("lat", None), data.pop("lng", None)
    coordinates = {"lat": lat, "lng": lng} if lat is not None and lng is not None else None
    return Job.model_validate({**data, "coordinates": coordinates})


class JobRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def upsert(self, job: JobResult | Job) -> Job:
        """Insert or update a job keyed on (source, source_job_id); returns it with id."""
        coords = getattr(job, "coordinates", None)
        values = {
            "source": job.source,
            "source_job_id": job.source_job_id,
            "title": job.title,
            "company": job.company,
            "location_text": job.location_text,
            "lat": coords.lat if coords else None,
            "lng": coords.lng if coords else None,
            "remote": job.remote,
            "url": job.url,
            "description": job.description,
            "salary_text": job.salary_text,
            "posted_at": job.posted_at,
            "scraped_at": datetime.now(timezone.utc),
        }
        with self._engine.begin() as conn:
            existing = conn.execute(
                select(jobs.c.id).where(
                    jobs.c.source == job.source,
                    jobs.c.source_job_id == job.source_job_id,
                )
            ).first()
            if existing is None:
                result = conn.execute(jobs.insert().values(**values))
                job_id = int(result.inserted_primary_key[0])
            else:
                job_id = int(existing[0])
                conn.execute(jobs.update().where(jobs.c.id == job_id).values(**values))
        return self.get(job_id)  # type: ignore[return-value]

    def get(self, job_id: int) -> Job | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                select(jobs).where(jobs.c.id == job_id)
            ).mappings().first()
        return _row_to_job(row) if row else None

    def find_by_url(self, url: str) -> Job | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                select(jobs).where(jobs.c.url == url)
            ).mappings().first()
        return _row_to_job(row) if row else None

    def list_all(self) -> list[Job]:
        with self._engine.connect() as conn:
            rows = conn.execute(
                select(jobs).order_by(jobs.c.scraped_at.desc())
            ).mappings().all()
        return [_row_to_job(r) for r in rows]
