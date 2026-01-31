---
name: URL Shortener Implementation
overview: "Implement the URL shortener backend per SPECIFICATION.md and project rules: core API (shorten, redirect, stats, admin top-urls), data model with expiration and visit count, async DB with pooling, logging middleware, health/ready, Alembic migrations, CLI for top-urls, Dockerfile and production Uvicorn, full test suite, and SCALABILITY.md documenting high-volume logging, multi-instance deployment, and traffic-spike mitigations."
todos: []
isProject: false
---

# URL Shortener Full Implementation Plan

## Current state

- **Skeleton only**: [app/api/endpoints.py](app/api/endpoints.py) has placeholder routes; [app/db/models.py](app/db/models.py) has `ShortURL` without `expires_at` or `visit_count`; [app/db/session.py](app/db/session.py) uses async engine but creates a new sessionmaker on every `get_session()` call; [app/middleware/logging.py](app/middleware/logging.py) is a stub.
- **Mismatch**: Endpoints use sync `Session` and `def` handlers while `get_session` yields `AsyncSession` — all route handlers must be `async` and use `AsyncSession`.
- **Missing**: No `migrations/` directory or `env.py`; no admin router or CLI; no health endpoint; no Pydantic request/response schemas; no short-code generation or validation; [SCALABILITY.md](SCALABILITY.md) is empty.
- **Rules**: Minimal comments (only where logic is non-obvious); no UI; config via env (DB_DSN, PORT, LOG_LEVEL).

---

## 1. SCALABILITY.md

Populate [SCALABILITY.md](SCALABILITY.md) as required by the spec (high-volume logging, multi-instance deployment, traffic spikes). This will drive design choices (e.g. logging strategy, optional rate limiting).

- **High-volume logging**: Recommend not writing every redirect to the DB inline; options: structured logging to stdout (collector ingests), background task / in-process queue that batches writes, or external queue (e.g. Redis/AMQP) + worker. State that the first implementation uses middleware + structured logging (timestamp, client IP, short_code) to stdout, with a note that batch/queue can be added for scale.
- **Multi-instance**: Stateless app; shared DB (PostgreSQL); connection pooling per process; no in-memory session storage for rate limiting if we add it — use Redis or accept best-effort per-instance. Mention risks: concurrent create for same custom code (unique constraint), visit_count increments (single UPDATE is safe).
- **Traffic spikes**: Connection pooling (async engine pool_size/max_overflow), async DB access, optional Redis cache for hot short_code → original_url, optional rate limiting (e.g. per-IP) with Redis or in-memory for single instance.

Implementation will: use pooling in [app/db/session.py](app/db/session.py), add health/ready endpoints, and keep logging in middleware (no per-request DB write for access logs), so the app aligns with SCALABILITY.md.

---

## 2. Data model and Alembic

- **Model** ([app/db/models.py](app/db/models.py)): Add to `ShortURL`: `expires_at: datetime | None`, `visit_count: int = 0`. Keep `original_url`, `short_code` (unique, indexed), `created_at`. Use `visit_count` on the main table for simple, efficient stats/top-URLs (spec: “Prefer simple, efficient queries for visit counts”).
- **Alembic**: Create `migrations/` and `migrations/versions/`. Add `env.py` that uses `asyncio.run()` and `run_sync()` for async engine (or sync URL from env for migrations only), loads `Base.metadata` from app models, and runs `context.run_migrations()`. Add initial migration (create `short_url` table with all columns and unique index on `short_code`). Use [.agents/skills/alembic/SKILL.md](.agents/skills/alembic/SKILL.md) and [.agents/skills/alembic/EXAMPLES.md](.agents/skills/alembic/EXAMPLES.md) for env and revision structure.
- **DB session** ([app/db/session.py](app/db/session.py)): Create a single `async_session_factory` (or `AsyncSessionLocal`) at module level with `create_async_engine(..., pool_size=..., max_overflow=...)`. `get_session` should yield from that factory (one session per request, no new factory per call). Turn off `echo` in production (use settings).

---

## 3. Configuration

- **Settings** ([app/core/setting.py](app/core/setting.py)): Add `PORT: int = 8000`, `LOG_LEVEL: str = "INFO"`, and optionally `BASE_URL` for building short URLs. Keep `DB_DSN`; ensure it supports async (e.g. `postgresql+asyncpg://...`). Document in [.env.example](.env.example) (PORT, LOG_LEVEL, DB_DSN, BASE_URL if used).

---

## 4. Short-code and schemas

- **Short code**: Alphanumeric (e.g. `string.ascii_letters + string.digits`), length 4–32. For generation: use `secrets` to produce a random code of desired length; ensure uniqueness by DB lookup or retry. For custom code: validate regex/length and return 409 if taken, 422 if invalid.
- **Pydantic schemas**: Add request/response schemas (e.g. in `app/schemas/` or inline in api): shorten input (original_url, optional custom short_code, optional expires_in_seconds or expires_at), shorten response (short_code, short_url); stats response (visit_count, created_at, expires_at); top-urls response (list of short_url, visit_count, original_url, created_at, expires_at). Use consistent field names with the spec.

---

## 5. API endpoints (async)

- **POST /shorten**: Parse body (original_url, optional custom short_code, optional expires_in_seconds or expires_at). Validate URL and optional custom code (4–32 alphanumeric). If custom code provided and taken → 409; if invalid → 422. Otherwise generate unique short code, compute expires_at if TTL given, insert `ShortURL`, return short_code and full short URL (base URL from config + short_code). Use `AsyncSession` and `async def`.
- **GET /{short_code}**: Resolve short_code (and exclude expired: `expires_at is None or expires_at > utcnow()`). If not found or expired → 404 or 410 (e.g. 410 when expired). Increment `visit_count` (single UPDATE), then return 302 redirect to original_url. Route order: mount more specific routes first so `/stats/...` and `/admin/...` are not captured by `/{short_code}`.
- **GET /stats/{short_code}**: Return visit_count, created_at, expires_at (and optionally mark expired). 404 if not found.
- **GET /admin/top-urls**: Query params `limit` (default 10), optional `skip`. Order by visit_count descending, return list of short URLs with visit counts and optional metadata. Exclude or mark expired per spec.
- **GET /health** or **GET /ready**: Health check for orchestrators (e.g. 200 + optional DB ping). Add to main app or small router.

Route structure: Define routers so that `/admin/top-urls` and `/stats/{short_code}` are registered before the catch-all `GET /{short_code}` (e.g. main router includes admin router at prefix `/admin`, and a route for `/stats/{short_code}`; then a final `GET /{short_code}`).

---

## 6. Logging middleware

- **Requirement**: Every access to a short URL (GET /{short_code}) must be logged with timestamp and client IP; no inline logging in each endpoint — use middleware or decorator.
- **Implementation** ([app/middleware/logging.py](app/middleware/logging.py)): Middleware that runs after the request. For requests that match “short URL redirect” (e.g. path is a single segment and method is GET and response status is 302), log one line with timestamp and client IP (and optionally short_code from path). Use `Request.client.host` (and X-Forwarded-For if present) for IP. Use Python `logging` or loguru; structure so it can be swapped to stdout JSON for production. Do not write to DB in middleware (align with SCALABILITY.md).

---

## 7. Rate limiting (optional but testable)

- Spec says: “Include tests for logging, rate limiting, and health checks.” So implement a minimal rate limit (e.g. per-IP) so that tests can cover it. Options: in-memory dict with a simple window (e.g. 100 req/min per IP) for single instance, or stub that can be replaced by Redis. Add middleware or dependency that returns 429 when exceeded. Document in SCALABILITY.md as a traffic-spike mitigation.

---

## 8. Admin CLI

- **Deliverable**: “Admin CLI module for top-urls” (e.g. `uv run python -m app.cli top-urls --limit 20`).
- Add [app/cli.py](app/cli.py) (or `app/cli/__main__.py`) that uses argparse or Typer, loads DB_DSN from env, creates sync or async engine/session (sync is fine for CLI), queries top URLs by visit_count with limit, prints table or JSON. Entry point: `python -m app.cli top-urls --limit 20`. Register in pyproject.toml as script or document run command.

---

## 9. Main app and production

- **main.py**: Lifespan optional (e.g. log startup). Include router for `/shorten`, `/stats/{short_code}`, `/admin/top-urls`, and `GET /{short_code}` in correct order; add health/ready. Apply logging and rate-limit middleware. No CORS unless required.
- **Production**: Run with Uvicorn bound to `0.0.0.0` and PORT from env, multiple workers (e.g. `--workers 4`). No `--reload`. Gunicorn + Uvicorn worker is an alternative; document both in README. Use [.agents/skills/fastapi-templates/SKILL.md](.agents/skills/fastapi-templates/SKILL.md) and [.agents/skills/async-python-patterns/SKILL.md](.agents/skills/async-python-patterns/SKILL.md) for async patterns and structure.

---

## 10. Docker and deployment

- **Dockerfile**: Multi-stage; minimal base (e.g. python:slim-bookworm); non-root user; copy only app and install production deps (uv or pip); run migrations (e.g. `alembic upgrade head`) then start Uvicorn (e.g. `uvicorn app.main:app --host 0.0.0.0 --port $PORT`). No dev tools in final image.
- **docker-compose** (optional): Service for app (build from Dockerfile, env FILE or env vars for DB_DSN, PORT), PostgreSQL service, healthcheck using `/health` or `/ready`.
- **.env.example**: DB_DSN, PORT, LOG_LEVEL, BASE_URL (if used).

---

## 11. Tests

- **Scope**: Unit and integration; DB fixtures; concurrency and edge cases; logging, rate limiting, health checks (per spec). Single command: `pytest` (or `uv run pytest`).
- **Setup**: [tests/conftest.py](tests/conftest.py) — async event_loop, test DB (e.g. in-memory SQLite with aiosqlite for async, or real PostgreSQL via env). Override `get_session` with test session; optionally run migrations or create_all from metadata. Use [.agents/skills/python-testing-patterns/SKILL.md](.agents/skills/python-testing-patterns/SKILL.md) and async fixtures (`@pytest.mark.asyncio`).
- **Tests**:
    - Shorten: success with generated code; custom code (valid and invalid); duplicate custom code → 409; expiration (expires_in_seconds / expires_at).
    - Redirect: 302 to original_url; 404 for unknown code; 410/404 for expired; visit_count increments once per redirect.
    - Stats: 200 with visit_count and dates; 404 for unknown/expired.
    - Admin top-urls: ordering by visit_count, limit/skip, optional expired handling.
    - Health/ready: 200 and optional DB check.
    - Logging: middleware logs timestamp and client IP for a redirect (e.g. capture logs and assert).
    - Rate limiting: e.g. exceed limit → 429.
    - Concurrency: e.g. multiple redirects for same code, visit_count final value.

---

## 12. Dependency and project tweaks

- **pyproject.toml**: Add dev deps if needed (pytest-asyncio, httpx, pytest-cov). Ensure `asyncpg` is present for async PostgreSQL. Script entry for CLI if desired (`[project.scripts]` or document `python -m app.cli`).
- **README**: How to run (uv, venv), env vars, migrate, run server, run tests, Docker, and reference to SCALABILITY.md.

---

## Skills and file summary

| Area          | Skill / reference                        | Key files                                           |
| ------------- | ---------------------------------------- | --------------------------------------------------- |
| Migrations    | alembic SKILL + EXAMPLES                 | `migrations/env.py`, `migrations/versions/`, models |
| Async         | async-python-patterns, fastapi-templates | `session.py`, all endpoints                         |
| API structure | fastapi-templates                        | `main.py`, routers, schemas                         |
| Tests         | python-testing-patterns                  | `tests/conftest.py`, `test_*.py`                    |
| Deployment    | spec + performance skill                 | Dockerfile, Uvicorn, settings                       |

---

## Implementation order (suggested)

1. Settings (PORT, LOG_LEVEL, BASE_URL) and .env.example
2. Model (expires_at, visit_count) and DB session (single factory, pooling)
3. Alembic migrations dir, env.py, initial migration
4. Schemas and short-code generation/validation
5. Endpoints (async): shorten, redirect, stats, admin top-urls, health/ready
6. Logging middleware (timestamp + IP for redirects)
7. Rate-limiting middleware (user should be able to disable it using the env)
8. CLI top-urls
9. Dockerfile and optional docker-compose
10. Tests (conftest, then all feature and middleware tests)
11. README and pyproject.toml script/config
12. SCALIBILITY.md based on the state of the project
