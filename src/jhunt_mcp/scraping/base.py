"""The pluggable job-source interface. Adding a board = one new JobSource subclass."""

from __future__ import annotations

from abc import ABC, abstractmethod

import httpx

from ..models import JobResult


class JobSource(ABC):
    """A single place jobs can be discovered from.

    Implementations should be polite (the shared client is pre-throttled) and
    tolerant of partial data — fill the JobResult fields they can, leave the
    rest as defaults.
    """

    #: Stable, lowercase identifier used in `sources=[...]` filters and Job.source.
    name: str

    def __init__(self, http: httpx.AsyncClient) -> None:
        self._http = http

    @abstractmethod
    async def search(
        self,
        query: str,
        location: str | None = None,
        remote: bool | None = None,
        limit: int = 25,
    ) -> list[JobResult]:
        """Return up to `limit` jobs matching `query`."""
        raise NotImplementedError
