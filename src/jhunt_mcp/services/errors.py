"""Service-layer exceptions (surfaced to tools as clear MCP errors)."""

from __future__ import annotations


class ServiceError(Exception):
    """Base class for expected, user-facing service errors."""


class GeoUnavailableError(ServiceError):
    """Geocoding was required but no Google Maps API key is configured."""


class InvalidStatusTransition(ServiceError):
    """An application status change is not allowed."""


class NotFoundError(ServiceError):
    """A referenced entity does not exist."""
