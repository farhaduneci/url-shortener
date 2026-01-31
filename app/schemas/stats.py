from datetime import datetime

from pydantic import BaseModel


class StatsResponse(BaseModel):
    visit_count: int
    created_at: datetime
    expires_at: datetime | None = None
