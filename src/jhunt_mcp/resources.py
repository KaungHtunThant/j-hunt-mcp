"""Read-only MCP resources. Each handler delegates to a service."""

from __future__ import annotations

import json

from mcp.server.fastmcp import FastMCP

from .context import app
from .models import ApplicationStatus


def _dump(models) -> str:
    return json.dumps([m.model_dump(mode="json") for m in models], indent=2)


def register_resources(mcp: FastMCP) -> None:
    @mcp.resource("profile://me")
    def profile_resource() -> str:
        """The stored job-hunt profile as JSON."""
        # Resources can't take a request Context the way tools do; use a fresh one.
        ctx = mcp.get_context()
        return app(ctx).profile.get().model_dump_json(indent=2)

    @mcp.resource("resume://current")
    def resume_resource() -> str:
        """The current resume text (empty if not set)."""
        ctx = mcp.get_context()
        return app(ctx).profile.get().resume_text or ""

    @mcp.resource("jobs://saved")
    def saved_jobs_resource() -> str:
        """All locally saved jobs as JSON."""
        ctx = mcp.get_context()
        return _dump(app(ctx).applications.list_saved_jobs())

    @mcp.resource("applications://{status}")
    def applications_resource(status: str) -> str:
        """Tracked applications for a status (use 'all' for every application)."""
        ctx = mcp.get_context()
        parsed = None if status.lower() == "all" else ApplicationStatus(status.lower())
        return _dump(app(ctx).applications.list(parsed))
