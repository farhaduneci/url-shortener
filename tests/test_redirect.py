from datetime import datetime, timedelta, timezone

import pytest
from httpx import AsyncClient

from app.db.models import ShortURL


@pytest.mark.asyncio
async def test_redirect_302(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com/target"},
    )
    assert r.status_code == 200
    short_code = r.json()["short_code"]
    r2 = await client.get(f"/{short_code}")
    assert r2.status_code == 302
    assert r2.headers.get("location") == "https://example.com/target"


@pytest.mark.asyncio
async def test_redirect_404_unknown_code(client: AsyncClient):
    r = await client.get("/nonexistent")
    assert r.status_code == 404


@pytest.mark.asyncio
async def test_redirect_410_expired(client: AsyncClient, db_session):
    past = datetime.now(timezone.utc).replace(tzinfo=None) - timedelta(hours=1)
    row = ShortURL(
        original_url="https://example.com",
        short_code="exp1red",
        expires_at=past,
    )
    db_session.add(row)
    await db_session.commit()
    r = await client.get("/exp1red")
    assert r.status_code == 410


@pytest.mark.asyncio
async def test_redirect_increments_visit_count(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
    )
    short_code = r.json()["short_code"]
    await client.get(f"/{short_code}")
    await client.get(f"/{short_code}")
    stats = await client.get(f"/stats/{short_code}")
    assert stats.status_code == 200
    assert stats.json()["visit_count"] == 2
