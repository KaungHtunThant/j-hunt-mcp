"""Job-discovery tools (search + geo). Thin adapters over JobSearchService/GeoService."""

from __future__ import annotations

from mcp.server.fastmcp import Context, FastMCP

from ..context import app
from ..models import (
    BoundingBox,
    Coordinates,
    GeocodeResult,
    GeoFilter,
    Job,
    JobSearchQuery,
)
from ..services import ServiceError


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    async def search_jobs(
        query: str,
        ctx: Context,
        location: str | None = None,
        radius_km: float | None = None,
        remote: bool | None = None,
        sources: list[str] | None = None,
        max_results: int = 25,
    ) -> list[Job]:
        """Search job listings across configured sources.

        Provide `location` + `radius_km` to restrict results to jobs near a place
        (requires GOOGLE_MAPS_API_KEY). Omit them for a plain keyword search.
        `sources` optionally restricts to named sources (e.g. ["remoteok"]).
        """
        try:
            return await app(ctx).job_search.search(
                JobSearchQuery(
                    query=query,
                    location=location,
                    radius_km=radius_km,
                    remote=remote,
                    sources=sources,
                    max_results=max_results,
                )
            )
        except ServiceError as exc:
            raise ValueError(str(exc)) from exc

    @mcp.tool()
    async def search_jobs_in_region(
        query: str,
        ne_lat: float,
        ne_lng: float,
        sw_lat: float,
        sw_lng: float,
        ctx: Context,
        remote: bool | None = None,
        sources: list[str] | None = None,
        max_results: int = 25,
    ) -> list[Job]:
        """Search jobs inside a map-selected rectangular region (a bounding box).

        Pass the north-east and south-west corners of the selected area.
        Requires GOOGLE_MAPS_API_KEY (job locations are geocoded to test containment).
        """
        bbox = BoundingBox(
            ne=Coordinates(lat=ne_lat, lng=ne_lng),
            sw=Coordinates(lat=sw_lat, lng=sw_lng),
        )
        try:
            return await app(ctx).job_search.search(
                JobSearchQuery(
                    query=query,
                    geo_filter=GeoFilter(bbox=bbox),
                    remote=remote,
                    sources=sources,
                    max_results=max_results,
                )
            )
        except ServiceError as exc:
            raise ValueError(str(exc)) from exc

    @mcp.tool()
    async def geocode_location(place: str, ctx: Context) -> GeocodeResult:
        """Resolve a place name to coordinates + a formatted address (Google Maps)."""
        try:
            return await app(ctx).geo.geocode(place)
        except ServiceError as exc:
            raise ValueError(str(exc)) from exc
