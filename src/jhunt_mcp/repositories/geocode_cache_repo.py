"""Persistent cache of geocoded place strings (saves Google Maps quota)."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import Engine, select

from ..models import Coordinates, GeocodeResult
from .tables import geocode_cache


def _normalize(query: str) -> str:
    return query.strip().lower()


class GeocodeCacheRepository:
    def __init__(self, engine: Engine) -> None:
        self._engine = engine

    def get(self, query: str) -> GeocodeResult | None:
        key = _normalize(query)
        with self._engine.connect() as conn:
            row = conn.execute(
                select(geocode_cache).where(geocode_cache.c.query_text == key)
            ).mappings().first()
        if row is None:
            return None
        return GeocodeResult(
            query=query,
            coordinates=Coordinates(lat=row["lat"], lng=row["lng"]),
            formatted_address=row["formatted_address"],
        )

    def put(self, result: GeocodeResult) -> None:
        key = _normalize(result.query)
        values = {
            "query_text": key,
            "lat": result.coordinates.lat,
            "lng": result.coordinates.lng,
            "formatted_address": result.formatted_address,
            "fetched_at": datetime.now(timezone.utc),
        }
        with self._engine.begin() as conn:
            exists = conn.execute(
                select(geocode_cache.c.query_text).where(
                    geocode_cache.c.query_text == key
                )
            ).first()
            if exists is None:
                conn.execute(geocode_cache.insert().values(**values))
            else:
                conn.execute(
                    geocode_cache.update()
                    .where(geocode_cache.c.query_text == key)
                    .values(**values)
                )
