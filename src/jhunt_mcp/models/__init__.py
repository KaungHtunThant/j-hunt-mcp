"""Pure Pydantic domain models, reusable across every layer."""

from .application import (
    ALLOWED_TRANSITIONS,
    Application,
    ApplicationStatus,
    ApplicationUpdate,
)
from .geo import BoundingBox, Coordinates, GeocodeResult, GeoFilter
from .job import Job, JobResult, JobSearchQuery
from .profile import Profile, ProfileUpdate

__all__ = [
    "ALLOWED_TRANSITIONS",
    "Application",
    "ApplicationStatus",
    "ApplicationUpdate",
    "BoundingBox",
    "Coordinates",
    "GeoFilter",
    "GeocodeResult",
    "Job",
    "JobResult",
    "JobSearchQuery",
    "Profile",
    "ProfileUpdate",
]
