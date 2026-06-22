"""Low-level geo helpers: pure distance math + a thin Google Maps geocoding client.

Business logic (caching, filtering jobs) lives in services/geo_service.py.
"""

from __future__ import annotations

import math

import httpx

from .models import Coordinates, GeocodeResult

GEOCODE_URL = "https://maps.googleapis.com/maps/api/geocode/json"
EARTH_RADIUS_KM = 6371.0088


def haversine_km(a: Coordinates, b: Coordinates) -> float:
    """Great-circle distance between two points, in kilometers."""
    lat1, lon1, lat2, lon2 = map(math.radians, (a.lat, a.lng, b.lat, b.lng))
    dlat = lat2 - lat1
    dlon = lon2 - lon1
    h = math.sin(dlat / 2) ** 2 + math.cos(lat1) * math.cos(lat2) * math.sin(dlon / 2) ** 2
    return 2 * EARTH_RADIUS_KM * math.asin(math.sqrt(h))


class GoogleMapsClient:
    """Minimal async client for the Google Maps Geocoding API."""

    def __init__(self, http: httpx.AsyncClient, api_key: str) -> None:
        self._http = http
        self._api_key = api_key

    async def geocode(self, place: str) -> GeocodeResult | None:
        """Resolve a place string to coordinates; None if not found."""
        resp = await self._http.get(
            GEOCODE_URL, params={"address": place, "key": self._api_key}
        )
        resp.raise_for_status()
        data = resp.json()
        results = data.get("results") or []
        if data.get("status") != "OK" or not results:
            return None
        top = results[0]
        loc = top["geometry"]["location"]
        return GeocodeResult(
            query=place,
            coordinates=Coordinates(lat=loc["lat"], lng=loc["lng"]),
            formatted_address=top.get("formatted_address", place),
        )
