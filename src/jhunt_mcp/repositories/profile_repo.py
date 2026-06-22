"""Persistence for the single Profile record."""

from __future__ import annotations

from sqlalchemy import Engine, select

from ..models import Profile
from .tables import profiles

PROFILE_ID = 1  # the profile is a singleton row


class ProfileRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self) -> Profile:
        """Return the stored profile, or an empty default if none exists yet."""
        with self._engine.connect() as conn:
            row = conn.execute(
                select(profiles).where(profiles.c.id == PROFILE_ID)
            ).mappings().first()
        if row is None:
            return Profile()
        data = dict(row)
        data.pop("id", None)
        return Profile.model_validate(data)

    def save(self, profile: Profile) -> Profile:
        """Upsert the singleton profile row."""
        values = profile.model_dump()
        with self._engine.begin() as conn:
            exists = conn.execute(
                select(profiles.c.id).where(profiles.c.id == PROFILE_ID)
            ).first()
            if exists is None:
                conn.execute(profiles.insert().values(id=PROFILE_ID, **values))
            else:
                conn.execute(
                    profiles.update().where(profiles.c.id == PROFILE_ID).values(**values)
                )
        return profile
