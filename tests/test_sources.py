"""Scraping source parsers (offline fixtures) + one mocked-network test."""

from __future__ import annotations

import httpx
import respx

from jhunt_mcp.scraping.sources.hn_hiring import (
    find_latest_thread_id,
    parse_hn_thread,
)
from jhunt_mcp.scraping.sources.remoteok import RemoteOkSource, parse_remoteok
from jhunt_mcp.scraping.sources.weworkremotely import parse_weworkremotely

REMOTEOK_PAYLOAD = [
    {"legal": "disclaimer"},  # first element is not a job
    {
        "id": 42,
        "position": "Senior Python Engineer",
        "company": "Acme",
        "location": "EU",
        "url": "https://remoteok.com/l/42",
        "date": "2026-06-01T00:00:00+00:00",
        "salary_min": 100000,
        "salary_max": 150000,
        "description": "build things",
    },
]

WWR_RSS = """<?xml version="1.0"?>
<rss><channel>
  <item>
    <title>Acme: Senior Go Engineer</title>
    <link>https://weworkremotely.com/listings/acme-go-123</link>
    <region>Worldwide</region>
    <pubDate>Mon, 01 Jun 2026 12:00:00 +0000</pubDate>
    <description>great job</description>
  </item>
</channel></rss>"""

HN_THREAD = {
    "children": [
        {
            "type": "comment",
            "id": 5,
            "author": "bob",
            "created_at_i": 1750000000,
            "text": "<p>Acme | Python | REMOTE</p><p>Great backend role</p>",
        },
        {"type": "comment", "id": 6, "text": ""},  # empty -> skipped
    ]
}


def test_parse_remoteok_skips_legal_and_maps_fields():
    jobs = parse_remoteok(REMOTEOK_PAYLOAD)
    assert len(jobs) == 1
    job = jobs[0]
    assert job.source == "remoteok" and job.source_job_id == "42"
    assert job.title == "Senior Python Engineer" and job.remote is True
    assert job.salary_text == "100000–150000" and job.posted_at is not None


def test_parse_weworkremotely_splits_title():
    jobs = parse_weworkremotely(WWR_RSS)
    assert len(jobs) == 1
    assert jobs[0].company == "Acme" and jobs[0].title == "Senior Go Engineer"
    assert jobs[0].source_job_id == "acme-go-123"


def test_parse_hn_thread_extracts_text_and_remote_flag():
    jobs = parse_hn_thread(HN_THREAD)
    assert len(jobs) == 1  # empty comment skipped
    assert jobs[0].remote is True and "Acme" in jobs[0].title
    assert jobs[0].url == "https://news.ycombinator.com/item?id=5"


def test_find_latest_thread_id():
    payload = {"hits": [{"title": "Ask HN: Who is hiring? (June 2026)", "objectID": "999"}]}
    assert find_latest_thread_id(payload) == "999"


@respx.mock
async def test_remoteok_source_search_filters_by_query():
    respx.get("https://remoteok.com/api").mock(
        return_value=httpx.Response(200, json=REMOTEOK_PAYLOAD)
    )
    async with httpx.AsyncClient() as http:
        src = RemoteOkSource(http)
        hits = await src.search("python")
        misses = await src.search("rust")
    assert len(hits) == 1 and hits[0].title == "Senior Python Engineer"
    assert misses == []
