"""Application-tracking business logic: saving jobs and the application lifecycle."""

from __future__ import annotations

from datetime import datetime, timezone

from ..models import (
    ALLOWED_TRANSITIONS,
    Application,
    ApplicationStatus,
    ApplicationUpdate,
    Job,
    JobResult,
)
from ..repositories import ApplicationRepository, JobRepository
from .errors import InvalidStatusTransition, NotFoundError


class ApplicationService:
    def __init__(self, jobs: JobRepository, applications: ApplicationRepository) -> None:
        self._jobs = jobs
        self._applications = applications

    # -- saved jobs --------------------------------------------------------
    def save_job(self, job: JobResult | Job) -> Job:
        return self._jobs.upsert(job)

    def list_saved_jobs(self) -> list[Job]:
        return self._jobs.list_all()

    # -- applications ------------------------------------------------------
    def _resolve_job(self, job_id: int | None, url: str | None) -> Job:
        if job_id is not None:
            job = self._jobs.get(job_id)
            if job is None:
                raise NotFoundError(f"No job with id {job_id}")
            return job
        if url:
            existing = self._jobs.find_by_url(url)
            if existing is not None:
                return existing
            # Create a minimal manual job for an ad-hoc URL.
            return self._jobs.upsert(
                JobResult(source="manual", source_job_id=url, title=url, url=url)
            )
        raise ValueError("log_application requires either job_id or url")

    def log_application(
        self,
        job_id: int | None = None,
        url: str | None = None,
        status: ApplicationStatus = ApplicationStatus.APPLIED,
        notes: str | None = None,
        applied_at: datetime | None = None,
    ) -> Application:
        """Create or update the application for a job."""
        job = self._resolve_job(job_id, url)
        assert job.id is not None
        if status == ApplicationStatus.APPLIED and applied_at is None:
            applied_at = datetime.now(timezone.utc)

        existing = self._applications.find_by_job_id(job.id)
        if existing is not None:
            return self._apply_patch(
                existing,
                ApplicationUpdate(status=status, notes=notes, applied_at=applied_at),
            )
        return self._applications.create(
            Application(
                job_id=job.id, status=status, notes=notes, applied_at=applied_at
            )
        )

    def update_status(
        self, application_id: int, status: ApplicationStatus, notes: str | None = None
    ) -> Application:
        app = self._get_or_raise(application_id)
        return self._apply_patch(app, ApplicationUpdate(status=status, notes=notes))

    def set_next_action(
        self, application_id: int, when: datetime, note: str | None = None
    ) -> Application:
        self._get_or_raise(application_id)
        return self._applications.update(
            application_id,
            ApplicationUpdate(next_action_at=when, next_action_note=note),
        )  # type: ignore[return-value]

    def list(self, status: ApplicationStatus | None = None) -> list[Application]:
        return self._applications.list(status)

    # -- helpers -----------------------------------------------------------
    def _get_or_raise(self, application_id: int) -> Application:
        app = self._applications.get(application_id)
        if app is None:
            raise NotFoundError(f"No application with id {application_id}")
        return app

    def _apply_patch(self, app: Application, patch: ApplicationUpdate) -> Application:
        if patch.status is not None and patch.status != app.status:
            allowed = ALLOWED_TRANSITIONS.get(app.status, set())
            if patch.status not in allowed:
                raise InvalidStatusTransition(
                    f"Cannot move application {app.id} from {app.status.value} "
                    f"to {patch.status.value}."
                )
        return self._applications.update(app.id, patch)  # type: ignore[arg-type,return-value]
