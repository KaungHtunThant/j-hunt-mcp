"""Application context — the single dependency-injection seam.

Built once in the server lifespan and read by tools/resources via
`ctx.request_context.lifespan_context`.
"""

from __future__ import annotations

from dataclasses import dataclass

from mcp.server.fastmcp import Context

from .services import (
    ApplicationService,
    GeoService,
    JobSearchService,
    ProfileService,
)


@dataclass
class AppContext:
    profile: ProfileService
    applications: ApplicationService
    job_search: JobSearchService
    geo: GeoService


def app(ctx: Context) -> AppContext:
    """Fetch the AppContext from a request Context (used by tools/resources)."""
    return ctx.request_context.lifespan_context
