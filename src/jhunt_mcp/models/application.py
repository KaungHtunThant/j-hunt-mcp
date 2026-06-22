"""Application-tracking domain models."""

from __future__ import annotations

from datetime import datetime
from enum import Enum

from pydantic import BaseModel


class ApplicationStatus(str, Enum):
    """Lifecycle of a job application."""

    SAVED = "saved"
    APPLIED = "applied"
    INTERVIEW = "interview"
    OFFER = "offer"
    REJECTED = "rejected"


# Allowed forward transitions. Terminal states (offer/rejected) have no successors,
# but reopening to any state is permitted from anywhere via an explicit reset.
ALLOWED_TRANSITIONS: dict[ApplicationStatus, set[ApplicationStatus]] = {
    ApplicationStatus.SAVED: {ApplicationStatus.APPLIED, ApplicationStatus.REJECTED},
    ApplicationStatus.APPLIED: {ApplicationStatus.INTERVIEW, ApplicationStatus.REJECTED},
    ApplicationStatus.INTERVIEW: {
        ApplicationStatus.OFFER,
        ApplicationStatus.REJECTED,
    },
    ApplicationStatus.OFFER: {ApplicationStatus.REJECTED},
    ApplicationStatus.REJECTED: set(),
}


class Application(BaseModel):
    """A tracked application tied to a stored job."""

    id: int | None = None
    job_id: int
    status: ApplicationStatus = ApplicationStatus.SAVED
    applied_at: datetime | None = None
    next_action_at: datetime | None = None
    next_action_note: str | None = None
    notes: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class ApplicationUpdate(BaseModel):
    """A partial patch for an application (all fields optional)."""

    status: ApplicationStatus | None = None
    applied_at: datetime | None = None
    next_action_at: datetime | None = None
    next_action_note: str | None = None
    notes: str | None = None
