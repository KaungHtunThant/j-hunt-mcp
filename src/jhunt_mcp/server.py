"""FastMCP server entry point: lifespan wiring + registration."""

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from mcp.server.fastmcp import FastMCP

from .config import get_settings
from .context import AppContext
from .geo import GoogleMapsClient
from .repositories import (
    ApplicationRepository,
    GeocodeCacheRepository,
    JobRepository,
    ProfileRepository,
    create_db_engine,
    init_schema,
)
from .scraping import build_http_client, build_registry
from .services import (
    ApplicationService,
    GeoService,
    JobSearchService,
    ProfileService,
)


@asynccontextmanager
async def app_lifespan(_server: FastMCP) -> AsyncIterator[AppContext]:
    """Construct DB, HTTP client, repositories and services for the session."""
    settings = get_settings()
    engine = create_db_engine(settings)
    init_schema(engine)

    http = build_http_client(settings)
    try:
        maps_client = (
            GoogleMapsClient(http, settings.google_maps_api_key)
            if settings.google_maps_api_key
            else None
        )
        geo = GeoService(GeocodeCacheRepository(engine), maps_client)
        ctx = AppContext(
            profile=ProfileService(ProfileRepository(engine)),
            applications=ApplicationService(
                JobRepository(engine), ApplicationRepository(engine)
            ),
            job_search=JobSearchService(build_registry(http), geo),
            geo=geo,
        )
        yield ctx
    finally:
        await http.aclose()
        engine.dispose()


mcp = FastMCP("j-hunt", lifespan=app_lifespan)


# Register all capabilities against the shared `mcp` instance.
from .tools import register_tools  # noqa: E402
from . import prompts as _prompts  # noqa: E402,F401
from . import resources as _resources  # noqa: E402,F401

register_tools(mcp)
_resources.register_resources(mcp)
_prompts.register_prompts(mcp)


def main() -> None:
    """Console-script entry point (stdio transport)."""
    mcp.run()


if __name__ == "__main__":
    main()
