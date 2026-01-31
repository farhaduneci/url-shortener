from datetime import datetime

from pydantic import BaseModel, Field, HttpUrl, field_validator

from app.core.shortcode import validate_short_code


class ShortenRequest(BaseModel):
    original_url: HttpUrl
    short_code: str | None = Field(default=None, min_length=4, max_length=32)
    expires_in_seconds: int | None = Field(default=None, gt=0)
    expires_at: datetime | None = None

    @field_validator("short_code")
    @classmethod
    def short_code_alphanumeric(cls, v: str | None) -> str | None:
        if v is None:
            return v
        if not validate_short_code(v):
            raise ValueError("short_code must be 4-32 alphanumeric characters")
        return v


class ShortenResponse(BaseModel):
    short_code: str
    short_url: str
