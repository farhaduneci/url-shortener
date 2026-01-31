import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_shorten_creates_url(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com/page"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "short_code" in data
    assert "short_url" in data
    assert data["short_code"]
    assert data["short_url"].endswith("/" + data["short_code"])


@pytest.mark.asyncio
async def test_shorten_with_custom_code(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com", "short_code": "mycode"},
    )
    assert r.status_code == 200
    assert r.json()["short_code"] == "mycode"


@pytest.mark.asyncio
async def test_shorten_duplicate_custom_code_409(client: AsyncClient):
    await client.post(
        "/shorten",
        json={"original_url": "https://example.com", "short_code": "dup1"},
    )
    r = await client.post(
        "/shorten",
        json={"original_url": "https://other.com", "short_code": "dup1"},
    )
    assert r.status_code == 409


@pytest.mark.asyncio
async def test_shorten_invalid_custom_code_422(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com", "short_code": "ab"},
    )
    assert r.status_code == 422


@pytest.mark.asyncio
async def test_shorten_with_expires_in_seconds(client: AsyncClient):
    r = await client.post(
        "/shorten",
        json={"original_url": "https://example.com", "expires_in_seconds": 3600},
    )
    assert r.status_code == 200
    assert "short_code" in r.json()
