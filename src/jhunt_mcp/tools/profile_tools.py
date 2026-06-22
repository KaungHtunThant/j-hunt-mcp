"""Profile / resume tools. Thin adapters over ProfileService."""

from __future__ import annotations

from mcp.server.fastmcp import Context, FastMCP

from ..context import app
from ..models import Profile, ProfileUpdate


def register(mcp: FastMCP) -> None:
    @mcp.tool()
    def get_profile(ctx: Context) -> Profile:
        """Return the stored job-hunt profile (name, skills, resume, preferences)."""
        return app(ctx).profile.get()

    @mcp.tool()
    def update_profile(patch: ProfileUpdate, ctx: Context) -> Profile:
        """Update profile fields. Only the fields you pass are changed."""
        return app(ctx).profile.update(patch)

    @mcp.tool()
    def set_resume(resume_text: str, ctx: Context) -> Profile:
        """Store/replace the resume text used by the tailoring prompts."""
        return app(ctx).profile.set_resume(resume_text)
