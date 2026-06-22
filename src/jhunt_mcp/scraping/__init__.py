"""Pluggable web-scraping layer. Invoked only by JobSearchService."""

from .base import JobSource
from .registry import build_http_client, build_registry

__all__ = ["JobSource", "build_http_client", "build_registry"]
