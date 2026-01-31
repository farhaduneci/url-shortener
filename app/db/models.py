from datetime import datetime, timezone

from sqlmodel import Field, SQLModel


def _utc_now() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


class ShortURL(SQLModel, table=True):
    __tablename__ = "short_url"
    __table_args__ = {"extend_existing": True}

    id: int | None = Field(default=None, primary_key=True)
    original_url: str
    short_code: str = Field(unique=True, index=True)
    created_at: datetime = Field(default_factory=_utc_now)
    expires_at: datetime | None = Field(default=None)
    visit_count: int = Field(default=0)
