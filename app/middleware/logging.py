import logging
from datetime import datetime, timezone

from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware

logger = logging.getLogger("url_shortener.access")


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


class LoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        if request.method == "GET" and response.status_code == 302:
            path = request.scope.get("path", "")
            parts = path.strip("/").split("/")
            if len(parts) == 1 and parts[0]:
                short_code = parts[0]
                ts = datetime.now(timezone.utc).isoformat()
                ip = _client_ip(request)
                logger.info("short_url_access timestamp=%s client_ip=%s short_code=%s", ts, ip, short_code)
        return response


def add_logging_middleware(app):
    app.add_middleware(LoggingMiddleware)
