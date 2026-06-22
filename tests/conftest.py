"""Shared test fixtures."""

from __future__ import annotations

from pathlib import Path

import pytest

from jhunt_mcp.config import Settings
from jhunt_mcp.repositories import (
    ApplicationRepository,
    GeocodeCacheRepository,
    JobRepository,
    ProfileRepository,
    create_db_engine,
    init_schema,
)


@pytest.fixture
def engine(tmp_path: Path):
    eng = create_db_engine(Settings(db_path=tmp_path / "test.db"))
    init_schema(eng)
    yield eng
    eng.dispose()


@pytest.fixture
def repos(engine):
    return {
        "profile": ProfileRepository(engine),
        "jobs": JobRepository(engine),
        "applications": ApplicationRepository(engine),
        "geocode": GeocodeCacheRepository(engine),
    }
