from datetime import datetime

from pydantic import BaseModel


class TopUrlItem(BaseModel):
    short_code: str
    short_url: str
    original_url: str
    visit_count: int
    created_at: datetime
    expires_at: datetime | None = None


class TopUrlsResponse(BaseModel):
    items: list[TopUrlItem]
