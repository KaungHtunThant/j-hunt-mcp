"""Profile / resume business logic."""

from __future__ import annotations

from ..models import Profile, ProfileUpdate
from ..repositories import ProfileRepository


class ProfileService:
    def __init__(self, repo: ProfileRepository) -> None:
        self._repo = repo

    def get(self) -> Profile:
        return self._repo.get()

    def update(self, patch: ProfileUpdate) -> Profile:
        """Merge a partial patch onto the stored profile and persist it."""
        current = self._repo.get()
        merged = current.model_copy(update=patch.model_dump(exclude_none=True))
        return self._repo.save(merged)

    def set_resume(self, resume_text: str) -> Profile:
        return self.update(ProfileUpdate(resume_text=resume_text))
