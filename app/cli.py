import argparse
import asyncio
import os
import sys

from sqlalchemy.ext.asyncio import create_async_engine
from sqlmodel import select
from sqlalchemy.orm import sessionmaker
from sqlmodel.ext.asyncio.session import AsyncSession

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.db.models import ShortURL


def get_engine():
    dsn = os.getenv("DB_DSN")
    if not dsn:
        print("DB_DSN not set", file=sys.stderr)
        sys.exit(1)
    return create_async_engine(dsn, echo=False)


async def top_urls(limit: int = 10, skip: int = 0, json_output: bool = False):
    engine = get_engine()
    async_session = sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)
    async with async_session() as session:
        result = await session.exec(
            select(ShortURL).order_by(ShortURL.visit_count.desc()).limit(limit).offset(skip)
        )
        rows = result.all()
    await engine.dispose()
    if json_output:
        import json
        data = [
            {
                "short_code": r.short_code,
                "original_url": r.original_url,
                "visit_count": r.visit_count,
                "created_at": r.created_at.isoformat() if r.created_at else None,
                "expires_at": r.expires_at.isoformat() if r.expires_at else None,
            }
            for r in rows
        ]
        print(json.dumps(data, indent=2))
    else:
        for i, r in enumerate(rows, start=skip + 1):
            exp = f" (expires: {r.expires_at})" if r.expires_at else ""
            print(f"{i}. {r.short_code} -> {r.original_url} (visits: {r.visit_count}){exp}")


def main():
    parser = argparse.ArgumentParser(prog="app.cli")
    subparsers = parser.add_subparsers(dest="command", required=True)
    top_parser = subparsers.add_parser("top-urls")
    top_parser.add_argument("--limit", type=int, default=20)
    top_parser.add_argument("--skip", type=int, default=0)
    top_parser.add_argument("--json", action="store_true", dest="json_output")
    args = parser.parse_args()
    if args.command == "top-urls":
        asyncio.run(top_urls(limit=args.limit, skip=args.skip, json_output=args.json_output))


if __name__ == "__main__":
    main()
