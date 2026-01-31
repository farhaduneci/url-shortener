import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_stats_returns_visit_count(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com"},
    )
    short_code = r.json()["short_code"]
    stats = await client.get(f"/stats/{short_code}")
    assert stats.status_code == 200
    data = stats.json()
    assert data["visit_count"] == 0
    assert "created_at" in data


@pytest.mark.asyncio
async def test_stats_404_unknown_code(client: AsyncClient):
    r = await client.get("/stats/nonexistent")
    assert r.status_code == 404
