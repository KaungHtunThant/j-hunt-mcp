"""Geographic domain models — shared by geo, scraping, and search."""

from __future__ import annotations

from pydantic import BaseModel, Field, model_validator


class Coordinates(BaseModel):
    """A latitude/longitude point (WGS84)."""

    lat: float = Field(ge=-90, le=90)
    lng: float = Field(ge=-180, le=180)


class BoundingBox(BaseModel):
    """A rectangular region — exactly what a map viewport/rectangle selection yields."""

    ne: Coordinates  # north-east corner
    sw: Coordinates  # south-west corner

    def contains(self, point: Coordinates) -> bool:
        lat_ok = self.sw.lat <= point.lat <= self.ne.lat
        # Handle the antimeridian (box wrapping past +/-180 longitude).
        if self.sw.lng <= self.ne.lng:
            lng_ok = self.sw.lng <= point.lng <= self.ne.lng
        else:
            lng_ok = point.lng >= self.sw.lng or point.lng <= self.ne.lng
        return lat_ok and lng_ok


class GeoFilter(BaseModel):
    """A spatial filter: either a bounding box OR a center point + radius."""

    bbox: BoundingBox | None = None
    center: Coordinates | None = None
    radius_km: float | None = Field(default=None, gt=0)

    @model_validator(mode="after")
    def _exactly_one_shape(self) -> GeoFilter:
        has_bbox = self.bbox is not None
        has_radius = self.center is not None and self.radius_km is not None
        if has_bbox == has_radius:  # both or neither
            raise ValueError(
                "GeoFilter requires either a bbox or (center + radius_km), not both."
            )
        return self


class GeocodeResult(BaseModel):
    """Resolved location for a place string."""

    query: str
    coordinates: Coordinates
    formatted_address: str
