"""Job-related domain models."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field

from .geo import Coordinates, GeoFilter


class JobResult(BaseModel):
    """Raw, normalized output from a scraping source — before persistence.

    Sources fill what they can; missing fields stay None.
    """

    source: str
    source_job_id: str
    title: str
    company: str | None = None
    location_text: str | None = None
    remote: bool = False
    url: str
    description: str | None = None
    salary_text: str | None = None
    posted_at: datetime | None = None


class Job(JobResult):
    """A job as stored/returned by the server (a JobResult plus persistence fields)."""

    id: int | None = None
    coordinates: Coordinates | None = None  # filled when geocoded
    scraped_at: datetime | None = None


class JobSearchQuery(BaseModel):
    """Inputs for a job search."""

    query: str
    location: str | None = None  # place string; geocoded + paired with radius_km
    radius_km: float | None = Field(default=None, gt=0)  # used with `location`
    geo_filter: GeoFilter | None = None  # explicit bbox/region (map selection)
    remote: bool | None = None
    sources: list[str] | None = None  # restrict to named sources; None = all
    max_results: int = Field(default=25, ge=1, le=200)
