"""Source registry + a per-host rate limiter and a shared, polite HTTP client."""

from __future__ import annotations

import asyncio
import time
from urllib.parse import urlsplit

import httpx

from ..config import Settings
from .base import JobSource


class RateLimiter:
    """Enforces a minimum interval between requests to the same host."""

    def __init__(self, min_interval: float) -> None:
        self._min_interval = min_interval
        self._locks: dict[str, asyncio.Lock] = {}
        self._last: dict[str, float] = {}

    async def acquire(self, url: str) -> None:
        host = urlsplit(url).netloc
        lock = self._locks.setdefault(host, asyncio.Lock())
        async with lock:
            now = time.monotonic()
            wait = self._min_interval - (now - self._last.get(host, 0.0))
            if wait > 0:
                await asyncio.sleep(wait)
            self._last[host] = time.monotonic()


class ThrottledClient(httpx.AsyncClient):
    """httpx client that rate-limits every request by host."""

    def __init__(self, limiter: RateLimiter, **kwargs) -> None:
        super().__init__(**kwargs)
        self._limiter = limiter

    async def request(self, method: str, url, *args, **kwargs):  # type: ignore[override]
        await self._limiter.acquire(str(url))
        return await super().request(method, url, *args, **kwargs)


def build_http_client(settings: Settings) -> httpx.AsyncClient:
    limiter = RateLimiter(settings.rate_limit_per_host)
    return ThrottledClient(
        limiter,
        headers={"User-Agent": settings.user_agent},
        timeout=settings.request_timeout,
        follow_redirects=True,
    )


def build_registry(http: httpx.AsyncClient) -> dict[str, JobSource]:
    """Construct the default set of enabled job sources."""
    # Imported here to avoid a circular import at module load.
    from .sources.hn_hiring import HackerNewsHiringSource
    from .sources.remoteok import RemoteOkSource
    from .sources.weworkremotely import WeWorkRemotelySource

    sources: list[JobSource] = [
        RemoteOkSource(http),
        WeWorkRemotelySource(http),
        HackerNewsHiringSource(http),
    ]
    return {s.name: s for s in sources}
