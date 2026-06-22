"""Application-tracking tools. Thin adapters over ApplicationService."""

from __future__ import annotations

from datetime import datetime

from mcp.server.fastmcp import Context, FastMCP

from ..context import app
from ..models import Application, ApplicationStatus, Job
from ..services import ServiceError


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    def save_job(job: Job, ctx: Context) -> Job:
        """Persist a job (e.g. one returned by search) so it can be tracked."""
        return app(ctx).applications.save_job(job)

    @mcp.tool()
    def list_saved_jobs(ctx: Context) -> list[Job]:
        """List all jobs that have been saved locally."""
        return app(ctx).applications.list_saved_jobs()

    @mcp.tool()
    def log_application(
        ctx: Context,
        job_id: int | None = None,
        url: str | None = None,
        status: ApplicationStatus = ApplicationStatus.APPLIED,
        notes: str | None = None,
        applied_at: datetime | None = None,
    ) -> Application:
        """Record an application for a job (by saved job_id or an ad-hoc url).

        Creates the application, or updates the existing one for that job.
        """
        try:
            return app(ctx).applications.log_application(
                job_id=job_id,
                url=url,
                status=status,
                notes=notes,
                applied_at=applied_at,
            )
        except (ServiceError, ValueError) as exc:
            raise ValueError(str(exc)) from exc

    @mcp.tool()
    def update_application_status(
        application_id: int,
        status: ApplicationStatus,
        ctx: Context,
        notes: str | None = None,
    ) -> Application:
        """Move an application to a new status (validates allowed transitions)."""
        try:
            return app(ctx).applications.update_status(application_id, status, notes)
        except ServiceError as exc:
            raise ValueError(str(exc)) from exc

    @mcp.tool()
    def set_next_action(
        application_id: int,
        when: datetime,
        ctx: Context,
        note: str | None = None,
    ) -> Application:
        """Set a follow-up reminder (date + note) on an application."""
        try:
            return app(ctx).applications.set_next_action(application_id, when, note)
        except ServiceError as exc:
            raise ValueError(str(exc)) from exc

    @mcp.tool()
    def list_applications(
        ctx: Context, status: ApplicationStatus | None = None
    ) -> list[Application]:
        """List tracked applications, optionally filtered by status."""
        return app(ctx).applications.list(status)
