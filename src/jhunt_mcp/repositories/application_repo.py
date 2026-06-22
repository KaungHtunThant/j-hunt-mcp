"""Persistence for tracked applications."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Engine, select

from ..models import Application, ApplicationStatus, ApplicationUpdate
from .tables import applications


def _row_to_application(row: dict) -> Application:
    return Application.model_validate(dict(row))


class ApplicationRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def create(self, application: Application) -> Application:
        now = datetime.now(timezone.utc)
        values = application.model_dump(exclude={"id"})
        values["created_at"] = now
        values["updated_at"] = now
        values["status"] = application.status.value
        with self._engine.begin() as conn:
            result = conn.execute(applications.insert().values(**values))
            app_id = int(result.inserted_primary_key[0])
        return self.get(app_id)  # type: ignore[return-value]

    def get(self, app_id: int) -> Application | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                select(applications).where(applications.c.id == app_id)
            ).mappings().first()
        return _row_to_application(row) if row else None

    def find_by_job_id(self, job_id: int) -> Application | None:
        with self._engine.connect() as conn:
            row = conn.execute(
                select(applications).where(applications.c.job_id == job_id)
            ).mappings().first()
        return _row_to_application(row) if row else None

    def update(self, app_id: int, patch: ApplicationUpdate) -> Application | None:
        values = patch.model_dump(exclude_none=True)
        if "status" in values and isinstance(values["status"], ApplicationStatus):
            values["status"] = values["status"].value
        values["updated_at"] = datetime.now(timezone.utc)
        with self._engine.begin() as conn:
            conn.execute(
                applications.update().where(applications.c.id == app_id).values(**values)
            )
        return self.get(app_id)

    def list(self, status: ApplicationStatus | None = None) -> list[Application]:
        stmt = select(applications).order_by(applications.c.updated_at.desc())
        if status is not None:
            stmt = stmt.where(applications.c.status == status.value)
        with self._engine.connect() as conn:
            rows = conn.execute(stmt).mappings().all()
        return [_row_to_application(r) for r in rows]
