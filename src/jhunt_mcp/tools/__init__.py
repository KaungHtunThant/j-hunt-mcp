"""Thin MCP tool adapters, split by domain. No business logic lives here."""

from __future__ import annotations

from mcp.server.fastmcp import FastMCP

from . import application_tools, profile_tools, search_tools


def register_tools(mcp: FastMCP) -> None:
    search_tools.register(mcp)
    application_tools.register(mcp)
    profile_tools.register(mcp)
