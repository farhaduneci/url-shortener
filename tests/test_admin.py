import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_top_urls_returns_list(client: AsyncClient):
    r = await client.get("/admin/top-urls")
    assert r.status_code == 200
    data = r.json()
    assert "items" in data
    assert isinstance(data["items"], list)


@pytest.mark.asyncio
async def test_top_urls_ordered_by_visits(client: AsyncClient):
    await client.post("/shorten", json={"original_url": "https://low.com"})
    r2 = await client.post("/shorten", json={"original_url": "https://high.com"})
    high_code = r2.json()["short_code"]
    await client.get(f"/{high_code}")
    await client.get(f"/{high_code}")
    r = await client.get("/admin/top-urls?limit=10")
    assert r.status_code == 200
    items = r.json()["items"]
    if len(items) >= 2:
        assert items[0]["visit_count"] >= items[1]["visit_count"]
