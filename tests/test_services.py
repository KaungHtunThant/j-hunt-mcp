"""Service business-logic tests (use real repos + fake sources/geocoder)."""

from __future__ import annotations

import pytest

from jhunt_mcp.models import (
    ApplicationStatus,
    Coordinates,
    GeocodeResult,
    GeoFilter,
    Job,
    JobResult,
    JobSearchQuery,
    ProfileUpdate,
)
from jhunt_mcp.repositories import (
    ApplicationRepository,
    GeocodeCacheRepository,
    JobRepository,
    ProfileRepository,
)
from jhunt_mcp.services import (
    ApplicationService,
    GeoService,
    InvalidStatusTransition,
    JobSearchService,
    ProfileService,
)
from jhunt_mcp.services.errors import GeoUnavailableError


class _FakeSource:
    def __init__(self, name, jobs, fail=False):
        self.name = name
        self._jobs = jobs
        self._fail = fail

    async def search(self, query, location, remote, limit):
        if self._fail:
            raise RuntimeError("boom")
        return self._jobs


class _FakeMaps:
    """Stand-in for GoogleMapsClient — maps known places to coords."""

    def __init__(self, table):
        self._table = table

    async def geocode(self, place):
        coords = self._table.get(place.lower())
        if coords is None:
            return None
        return GeocodeResult(query=place, coordinates=coords, formatted_address=place)


# -- ProfileService --------------------------------------------------------
def test_profile_partial_update_preserves_other_fields(engine):
    svc = ProfileService(ProfileRepository(engine))
    svc.update(ProfileUpdate(full_name="Ada", skills=["python"]))
    svc.update(ProfileUpdate(headline="Engineer"))  # must not wipe name/skills
    p = svc.get()
    assert p.full_name == "Ada" and p.skills == ["python"] and p.headline == "Engineer"


# -- ApplicationService ----------------------------------------------------
def _app_service(engine) -> ApplicationService:
    return ApplicationService(JobRepository(engine), ApplicationRepository(engine))


def test_log_application_creates_manual_job_from_url(engine):
    svc = _app_service(engine)
    app = svc.log_application(url="http://acme/jobs/1")
    assert app.status == ApplicationStatus.APPLIED and app.applied_at is not None
    saved = svc.list_saved_jobs()
    assert saved[0].source == "manual" and saved[0].url == "http://acme/jobs/1"


def test_application_status_transitions(engine):
    svc = _app_service(engine)
    job = svc.save_job(JobResult(source="s", source_job_id="1", title="A", url="u"))
    app = svc.log_application(job_id=job.id, status=ApplicationStatus.SAVED)
    app = svc.update_status(app.id, ApplicationStatus.APPLIED)
    app = svc.update_status(app.id, ApplicationStatus.INTERVIEW)
    assert app.status == ApplicationStatus.INTERVIEW
    with pytest.raises(InvalidStatusTransition):
        svc.update_status(app.id, ApplicationStatus.SAVED)  # can't go backwards


def test_log_application_requires_identifier(engine):
    with pytest.raises(ValueError):
        _app_service(engine).log_application()


# -- JobSearchService ------------------------------------------------------
async def test_search_dedupes_and_isolates_source_failures(engine):
    geo = GeoService(GeocodeCacheRepository(engine), None)
    dup = [
        JobResult(source="a", source_job_id="1", title="X", url="http://x/1"),
        JobResult(source="a", source_job_id="1", title="dup", url="http://x/1"),
    ]
    svc = JobSearchService(
        {"a": _FakeSource("a", dup), "bad": _FakeSource("bad", [], fail=True)}, geo
    )
    jobs = await svc.search(JobSearchQuery(query="x"))
    assert len(jobs) == 1  # deduped, bad source swallowed


async def test_search_source_selection(engine):
    geo = GeoService(GeocodeCacheRepository(engine), None)
    svc = JobSearchService(
        {
            "a": _FakeSource("a", [JobResult(source="a", source_job_id="1", title="A", url="ua")]),
            "b": _FakeSource("b", [JobResult(source="b", source_job_id="2", title="B", url="ub")]),
        },
        geo,
    )
    jobs = await svc.search(JobSearchQuery(query="x", sources=["b"]))
    assert [j.source for j in jobs] == ["b"]


# -- GeoService ------------------------------------------------------------
async def test_geocode_cache_first_then_client(engine):
    cache = GeocodeCacheRepository(engine)
    svc = GeoService(cache, _FakeMaps({"berlin": Coordinates(lat=52.5, lng=13.4)}))
    first = await svc.geocode("Berlin")  # hits client, populates cache
    assert first.coordinates.lat == 52.5
    assert cache.get("Berlin") is not None  # cached


async def test_geocode_without_key_raises(engine):
    svc = GeoService(GeocodeCacheRepository(engine), None)
    with pytest.raises(GeoUnavailableError):
        await svc.geocode("Nowhere")


async def test_filter_jobs_by_radius(engine):
    coords = {
        "berlin": Coordinates(lat=52.52, lng=13.40),
        "paris": Coordinates(lat=48.85, lng=2.35),
    }
    svc = GeoService(GeocodeCacheRepository(engine), _FakeMaps(coords))
    jobs = [
        Job(source="s", source_job_id="1", title="near", url="u1", location_text="Berlin"),
        Job(source="s", source_job_id="2", title="far", url="u2", location_text="Paris"),
    ]
    center = coords["berlin"]
    kept = await svc.filter_jobs(jobs, GeoFilter(center=center, radius_km=100))
    assert [j.title for j in kept] == ["near"]
    assert kept[0].coordinates is not None  # coords attached
