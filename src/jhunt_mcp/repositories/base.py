"""Database bootstrap — engine creation and schema initialization."""

from __future__ import annotations

from pathlib import Path

from sqlalchemy import Engine, create_engine

from ..config import Settings
from .tables import metadata


def create_db_engine(settings: Settings) -> Engine:
    """Create the SQLite engine, ensuring the parent directory exists."""
    db_path = settings.db_path
    if db_path.parent and str(db_path.parent) not in ("", "."):
        Path(db_path.parent).mkdir(parents=True, exist_ok=True)
    # check_same_thread=False: the MCP server may touch the DB from worker threads.
    return create_engine(
        settings.db_url,
        connect_args={"check_same_thread": False},
        future=True,
    )


def init_schema(engine: Engine) -> None:
    """Create all tables if they do not yet exist."""
    metadata.create_all(engine)
