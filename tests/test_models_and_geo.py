"""Domain model invariants and pure geo math."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from jhunt_mcp.geo import haversine_km
from jhunt_mcp.models import BoundingBox, Coordinates, GeoFilter


def _bbox() -> BoundingBox:
    return BoundingBox(ne=Coordinates(lat=53, lng=14), sw=Coordinates(lat=52, lng=13))


def test_bbox_contains():
    box = _bbox()
    assert box.contains(Coordinates(lat=52.5, lng=13.4))
    assert not box.contains(Coordinates(lat=40, lng=-3))


def test_bbox_antimeridian_wrap():
    box = BoundingBox(ne=Coordinates(lat=10, lng=-170), sw=Coordinates(lat=-10, lng=170))
    assert box.contains(Coordinates(lat=0, lng=179))
    assert box.contains(Coordinates(lat=0, lng=-179))
    assert not box.contains(Coordinates(lat=0, lng=0))


def test_geofilter_requires_exactly_one_shape():
    with pytest.raises(ValidationError):
        GeoFilter()  # neither
    with pytest.raises(ValidationError):
        GeoFilter(bbox=_bbox(), center=Coordinates(lat=1, lng=1), radius_km=5)  # both
    assert GeoFilter(center=Coordinates(lat=1, lng=1), radius_km=5).radius_km == 5


def test_haversine_known_distance():
    berlin = Coordinates(lat=52.52, lng=13.40)
    paris = Coordinates(lat=48.85, lng=2.35)
    assert round(haversine_km(berlin, paris)) == 878
