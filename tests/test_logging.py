import logging
import pytest
from httpx import AsyncClient


@pytest.mark.asyncio
async def test_redirect_logs_access(client: AsyncClient, caplog):
    with caplog.at_level(logging.INFO, logger="url_shortener.access"):
        r = await client.post(
            "/shorten",
            json={"original_url": "https://example.com"},
        )
        short_code = r.json()["short_code"]
        await client.get(f"/{short_code}")
    assert any("short_url_access" in rec.message for rec in caplog.records)
    assert any("short_code=" in rec.message for rec in caplog.records)
