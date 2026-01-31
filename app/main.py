from fastapi import FastAPI

from app.api import admin, endpoints
from app.middleware.logging import add_logging_middleware
from app.middleware.rate_limit import add_rate_limit_middleware

app = FastAPI()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/ready")
def ready():
    return {"status": "ready"}


app.include_router(admin.router, prefix="/admin")
app.include_router(endpoints.router)

add_rate_limit_middleware(app)
add_logging_middleware(app)
