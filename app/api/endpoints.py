from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import RedirectResponse
from sqlalchemy import update
from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from app.core.setting import settings
from app.core.shortcode import generate_short_code
from app.db.models import ShortURL
from app.db.session import get_session
from app.schemas import ShortenRequest, ShortenResponse, StatsResponse

router = APIRouter()


@router.post("/shorten", response_model=ShortenResponse)
async def create_short_url(
    body: ShortenRequest,
    session: AsyncSession = Depends(get_session),
) -> ShortenResponse:
    original_url_str = str(body.original_url)
    expires_at = body.expires_at
    if body.expires_in_seconds is not None:
        expires_at = datetime.now(timezone.utc).replace(tzinfo=None) + timedelta(seconds=body.expires_in_seconds)

    if body.short_code is not None:
        existing = await session.exec(select(ShortURL).where(ShortURL.short_code == body.short_code))
        if existing.one_or_none() is not None:
            raise HTTPException(status_code=409, detail="short_code already taken")
        short_code = body.short_code
    else:
        for _ in range(10):
            short_code = generate_short_code(8)
            existing = await session.exec(select(ShortURL).where(ShortURL.short_code == short_code))
            if existing.one_or_none() is None:
                break
        else:
            raise HTTPException(status_code=500, detail="could not generate unique short_code")

    short_url_row = ShortURL(
        original_url=original_url_str,
        short_code=short_code,
        expires_at=expires_at,
    )
    session.add(short_url_row)
    await session.flush()
    short_url = f"{settings.BASE_URL.rstrip('/')}/{short_code}"
    return ShortenResponse(short_code=short_code, short_url=short_url)


@router.get("/stats/{short_code}", response_model=StatsResponse)
async def get_url_stats(
    short_code: str,
    session: AsyncSession = Depends(get_session),
) -> StatsResponse:
    row = (await session.exec(select(ShortURL).where(ShortURL.short_code == short_code))).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="not found")
    return StatsResponse(
        visit_count=row.visit_count,
        created_at=row.created_at,
        expires_at=row.expires_at,
    )


@router.get("/{short_code}")
async def redirect_to_url(
    short_code: str,
    session: AsyncSession = Depends(get_session),
):
    row = (await session.exec(select(ShortURL).where(ShortURL.short_code == short_code))).one_or_none()
    if row is None:
        raise HTTPException(status_code=404, detail="not found")
    now = datetime.now(timezone.utc).replace(tzinfo=None) if row.expires_at else None
    if row.expires_at is not None and now is not None and now >= row.expires_at:
        raise HTTPException(status_code=410, detail="gone")
    await session.exec(update(ShortURL).where(ShortURL.id == row.id).values(visit_count=ShortURL.visit_count + 1))
    return RedirectResponse(url=row.original_url, status_code=302)
