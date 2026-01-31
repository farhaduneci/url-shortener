from sqlmodel import select
from sqlmodel.ext.asyncio.session import AsyncSession

from fastapi import APIRouter, Depends

from app.core.setting import settings
from app.db.models import ShortURL
from app.db.session import get_session
from app.schemas import TopUrlItem, TopUrlsResponse

router = APIRouter()


@router.get("/top-urls", response_model=TopUrlsResponse)
async def top_urls(
    limit: int = 10,
    skip: int = 0,
    session: AsyncSession = Depends(get_session),
) -> TopUrlsResponse:
    result = await session.exec(
        select(ShortURL).order_by(ShortURL.visit_count.desc()).limit(limit).offset(skip)
    )
    rows = result.all()
    base = settings.BASE_URL.rstrip("/")
    items = [
        TopUrlItem(
            short_code=r.short_code,
            short_url=f"{base}/{r.short_code}",
            original_url=r.original_url,
            visit_count=r.visit_count,
            created_at=r.created_at,
            expires_at=r.expires_at,
        )
        for r in rows
    ]
    return TopUrlsResponse(items=items)
