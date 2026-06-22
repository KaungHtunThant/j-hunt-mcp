"""Profile / resume domain models."""

from __future__ import annotations

from pydantic import BaseModel, Field


class Profile(BaseModel):
    """The user's job-hunt profile (a single record)."""

    full_name: str | None = None
    headline: str | None = None
    skills: list[str] = Field(default_factory=list)
    years_experience: int | None = Field(default=None, ge=0)
    locations_preferred: list[str] = Field(default_factory=list)
    remote_ok: bool = True
    resume_text: str | None = None
    links: dict[str, str] = Field(default_factory=dict)  # e.g. {"github": "...", ...}


class ProfileUpdate(BaseModel):
    """A partial patch for the profile (all fields optional)."""

    full_name: str | None = None
    headline: str | None = None
    skills: list[str] | None = None
    years_experience: int | None = Field(default=None, ge=0)
    locations_preferred: list[str] | None = None
    remote_ok: bool | None = None
    resume_text: str | None = None
    links: dict[str, str] | None = None
