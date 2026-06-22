"""Geo business logic: cache-first geocoding and spatial filtering of jobs."""

from __future__ import annotations

from ..geo import GoogleMapsClient, haversine_km
from ..models import Coordinates, GeocodeResult, GeoFilter, Job
from ..repositories import GeocodeCacheRepository
from .errors import GeoUnavailableError


class GeoService:
    def __init__(
        self,
        cache: GeocodeCacheRepository,
        client: GoogleMapsClient | None,
    ) -> None:
        self._cache = cache
        self._client = client

    @property
    def available(self) -> bool:
        return self._client is not None

    async def geocode(self, place: str) -> GeocodeResult:
        """Resolve a place string to coordinates (cache-first).

        Raises GeoUnavailableError if no API key is configured and the place
        isn't already cached. Raises ValueError if the place can't be resolved.
        """
        cached = self._cache.get(place)
        if cached is not None:
            return cached
        if self._client is None:
            raise GeoUnavailableError(
                "Geocoding requires GOOGLE_MAPS_API_KEY; place not in cache: "
                f"{place!r}"
            )
        result = await self._client.geocode(place)
        if result is None:
            raise ValueError(f"Could not geocode location: {place!r}")
        self._cache.put(result)
        return result

    def _within(self, point: Coordinates, geo_filter: GeoFilter) -> bool:
        if geo_filter.bbox is not None:
            return geo_filter.bbox.contains(point)
        assert geo_filter.center is not None and geo_filter.radius_km is not None
        return haversine_km(point, geo_filter.center) <= geo_filter.radius_km

    async def filter_jobs(self, jobs: list[Job], geo_filter: GeoFilter) -> list[Job]:
        """Keep only jobs whose (geocoded) location falls inside the filter.

        Jobs with no resolvable location are dropped. Coordinates discovered
        here are attached to the returned Jobs.
        """
        kept: list[Job] = []
        for job in jobs:
            coords = job.coordinates
            if coords is None and job.location_text:
                try:
                    coords = (await self.geocode(job.location_text)).coordinates
                except ValueError:
                    coords = None  # unresolvable location -> drop from geo results
            if coords is None:
                continue
            if self._within(coords, geo_filter):
                kept.append(job.model_copy(update={"coordinates": coords}))
        return kept

    async def filter_from_location(
        self, jobs: list[Job], location: str, radius_km: float
    ) -> list[Job]:
        """Geocode `location`, build a radius filter, and apply it."""
        center = (await self.geocode(location)).coordinates
        return await self.filter_jobs(
            jobs, GeoFilter(center=center, radius_km=radius_km)
        )
