# Scalability Considerations

This document addresses my solutions for high-volume logging, multi-instance deployment, and traffic spikes.

## High-volume logging

Each access to a short URL (GET /{short_code} returning 302) is logged with timestamp and client IP via middleware; the implementation does **not** write these access logs to the database. Logging is done to stdout (Python `logging`), so:

- **Current approach**: Middleware logs one line per redirect (timestamp, client_ip, short_code) to the `url_shortener.access` logger. A log collector (e.g. Fluentd, Datadog, CloudWatch) can ingest stdout and ship to a central store.
- **Alternatives at scale**: If per-request DB writes for access logs were needed, prefer (1) structured logging to stdout and external ingestion, (2) an in-process queue that batches writes in a background task, or (3) an external queue (e.g. Redis/AMQP) plus a worker that writes to DB or analytics. The current design keeps the hot path free of DB write contention.

## Multi-instance deployment

The application is **stateless**; all persistent state is in PostgreSQL.

- **Shared DB**: Run multiple instances behind a load balancer; all use the same DB_DSN. Connection pooling is per process (pool_size/max_overflow in `app/db/session.py`).
- **Risks**: (1) **Custom short code**: Two requests creating the same custom code concurrently can both pass the “exists” check; one will succeed and the other will hit a unique constraint (handled as 409 or 5xx). Use DB-level unique constraint and retry or return 409. (2) **visit_count**: A single UPDATE per redirect is safe; no cross-instance coordination needed.
- **Rate limiting**: The default in-memory rate limiter is per process. For multi-instance, use a shared store (e.g. Redis) or accept best-effort per-instance limits; set RATE_LIMIT_ENABLED=false and put rate limiting at the edge (e.g. API gateway) if needed.

## Traffic spikes

- **Connection pooling**: Async engine uses pool_size and max_overflow (PostgreSQL only) to avoid opening a new connection per request.
- **Async DB access**: All DB operations are async to avoid blocking the event loop under concurrency.
- **Caching**: Optional: add a Redis (or in-memory) cache for short_code → original_url to reduce DB reads on hot redirects.
- **Rate limiting**: In-memory per-IP limit (configurable, disable via RATE_LIMIT_ENABLED) helps avoid a single client overwhelming the service; for multi-instance, use Redis or edge rate limiting.
- **Health/ready**: GET /health and GET /ready allow orchestrators to route traffic only to healthy instances.
