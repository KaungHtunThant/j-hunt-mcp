"""Repository CRUD round-trips against a real (temp) SQLite DB."""

from __future__ import annotations

from jhunt_mcp.models import (
    Application,
    ApplicationStatus,
    ApplicationUpdate,
    Coordinates,
    GeocodeResult,
    JobResult,
    Profile,
)


def test_profile_roundtrip(repos):
    repo = repos["profile"]
    assert repo.get().remote_ok is True  # default when empty
    repo.save(Profile(full_name="Ada", skills=["python"], links={"gh": "x"}))
    got = repo.get()
    assert got.full_name == "Ada" and got.skills == ["python"] and got.links == {"gh": "x"}


def test_job_upsert_is_idempotent(repos):
    repo = repos["jobs"]
    j1 = repo.upsert(JobResult(source="s", source_job_id="1", title="A", url="http://x/1"))
    j2 = repo.upsert(JobResult(source="s", source_job_id="1", title="B", url="http://x/1"))
    assert j1.id == j2.id and j2.title == "B"
    assert len(repo.list_all()) == 1
    assert repo.find_by_url("http://x/1").id == j1.id


def test_application_crud_and_list(repos):
    job = repos["jobs"].upsert(JobResult(source="s", source_job_id="9", title="A", url="u"))
    repo = repos["applications"]
    app = repo.create(Application(job_id=job.id))
    assert app.created_at is not None and app.status == ApplicationStatus.SAVED
    updated = repo.update(app.id, ApplicationUpdate(status=ApplicationStatus.APPLIED))
    assert updated.status == ApplicationStatus.APPLIED
    assert len(repo.list(ApplicationStatus.APPLIED)) == 1
    assert len(repo.list(ApplicationStatus.SAVED)) == 0


def test_geocode_cache_is_case_insensitive(repos):
    repo = repos["geocode"]
    assert repo.get("Berlin") is None
    repo.put(
        GeocodeResult(
            query="Berlin",
            coordinates=Coordinates(lat=52.52, lng=13.4),
            formatted_address="Berlin, DE",
        )
    )
    assert repo.get("berlin").formatted_address == "Berlin, DE"
