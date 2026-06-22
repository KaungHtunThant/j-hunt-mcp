"""SQLAlchemy table definitions — the *storage* shape, kept separate from the
pure Pydantic domain models. Repositories convert between the two."""

from __future__ import annotations

from sqlalchemy import (
    JSON,
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    MetaData,
    String,
    Table,
    Text,
    UniqueConstraint,
)

metadata = MetaData()

profiles = Table(
    "profiles",
    metadata,
    Column("id", Integer, primary_key=True),  # single row, id == 1
    Column("full_name", String),
    Column("headline", String),
    Column("skills", JSON, nullable=False, default=list),
    Column("years_experience", Integer),
    Column("locations_preferred", JSON, nullable=False, default=list),
    Column("remote_ok", Boolean, nullable=False, default=True),
    Column("resume_text", Text),
    Column("links", JSON, nullable=False, default=dict),
)

jobs = Table(
    "jobs",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("source", String, nullable=False),
    Column("source_job_id", String, nullable=False),
    Column("title", String, nullable=False),
    Column("company", String),
    Column("location_text", String),
    Column("lat", Float),
    Column("lng", Float),
    Column("remote", Boolean, nullable=False, default=False),
    Column("url", String, nullable=False),
    Column("description", Text),
    Column("salary_text", String),
    Column("posted_at", DateTime),
    Column("scraped_at", DateTime),
    UniqueConstraint("source", "source_job_id", name="uq_job_source"),
)

applications = Table(
    "applications",
    metadata,
    Column("id", Integer, primary_key=True),
    Column("job_id", Integer, ForeignKey("jobs.id"), nullable=False),
    Column("status", String, nullable=False, default="saved"),
    Column("applied_at", DateTime),
    Column("next_action_at", DateTime),
    Column("next_action_note", String),
    Column("notes", Text),
    Column("created_at", DateTime),
    Column("updated_at", DateTime),
)

geocode_cache = Table(
    "geocode_cache",
    metadata,
    Column("query_text", String, primary_key=True),
    Column("lat", Float, nullable=False),
    Column("lng", Float, nullable=False),
    Column("formatted_address", String, nullable=False),
    Column("fetched_at", DateTime),
)
