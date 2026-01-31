# URL Shortener (R302)

## Objective

Build a minimal, production-ready URL shortening service (similar to bit.ly) using Python and FastAPI. The system must generate short URLs, redirect users to the original URL, and collect basic access statistics. Focus: clean architecture, correctness, performance, and scalability. No UI required.

This document is a clear engineering spec for direct implementation by humans or tools.

## CORE FUNCTIONAL REQUIREMENTS

1. URL Shortening
    - Accept a long/original URL from a client.
    - Generate a unique short code (or accept an optional custom short code).
    - Return a short URL that embeds this code.

2. Redirection
    - When a client requests a short URL:
        - Look up the corresponding original URL.
        - Respond with an HTTP redirect to the original URL.
    - If the short URL has expired or does not exist, return an appropriate error (e.g. 404 or 410).

3. Statistics
    - Track how many times each short URL is accessed.
    - Expose an endpoint to retrieve visit statistics per short code.

4. Custom Short Code (optional)
    - Allow the client to supply a desired short code when creating a short URL (e.g. in POST /shorten).
    - If the custom code is already taken or invalid, return an error (e.g. 409 Conflict or 422).
    - Validation: define allowed character set and length (e.g. alphanumeric, 4–32 chars).

5. Expiration Time
    - Each short URL may have an optional expiration time (TTL or expires_at).
    - After expiration, GET /{short_code} must not redirect to the original URL; return 410 Gone or 404.
    - Expired entries may be hidden from stats/top-URLs or clearly marked as expired.

6. Admin – Top URLs
    - Provide a simple Admin mechanism to view "top" URLs (e.g. by visit count).
    - Implement as either or both:
        - CLI command (e.g. uv run python -m app.cli top-urls --limit 20)
        - API endpoint (e.g. GET /admin/top-urls?limit=20).
    - Access may be unprotected in this spec; in production, protect with auth or network.

## API SPECIFICATION

Implement using FastAPI.

Endpoints

  POST /shorten

    Input (JSON): long/original URL; optional custom short_code; optional expires_in_seconds or expires_at.
    Output (JSON): generated or accepted short code and full short URL.

  GET /{short_code}

    Resolve short_code to original URL and respond with HTTP redirect (e.g. 302).
    If not found or expired: 404 or 410.

  GET /stats/{short_code}

    Output: number of times the short URL has been accessed (and optionally created_at, expires_at if applicable).

  GET /admin/top-urls

    Query params: e.g. limit (default 10), optionally skip/offset.
    Output: list of short URLs with visit counts (and optionally original_url, created_at, expires_at), ordered by visits descending.


DATA MODEL
----------

Use SQLAlchemy or SQLModel.

Required / recommended fields on the main table:

  * original_url   (string)
  * short_code     (string, unique, indexed)
  * created_at     (timestamp)
  * expires_at     (timestamp, nullable) – optional TTL/expiration
  * visit_count    (integer, or use a separate visits/logs table)

Visit tracking: either a visit_counter on the main table or a separate visits/logs table. Prefer simple, efficient queries for visit counts.

Database schema changes: Alembic migrations.


LOGGING REQUIREMENTS
--------------------

  * Each access to a short URL must be logged with:
    - Timestamp
    - Client IP address

  * Do not implement logging inline in each endpoint. Use middleware or a decorator so that:
    - Logging logic is not duplicated
    - Code stays clean and reusable


PERFORMANCE REQUIREMENTS
------------------------

  * Use database connection pooling. Do not open a new DB connection per request.
  * Statistics and top-URLs queries must be simple and efficient (avoid heavy joins or multi-step queries where possible).


DEPLOYMENT AND PRODUCTION
-------------------------

The project must be deployable and fast in production. Include:

  * Optimized Dockerfile
    - Multi-stage build where appropriate (e.g. build deps vs runtime).
    - Non-root user, minimal base image (e.g. slim/bookworm or alpine).
    - Only production dependencies in the final image; no dev tools unless required for a specific image.

  * Uvicorn configuration for production
    - Run with appropriate workers (e.g. Gunicorn + Uvicorn workers, or Uvicorn with --workers).
    - Ensure Uvicorn is optimally configured for maximum performance in production environments
    - Bind to 0.0.0.0 and port via env (e.g. PORT).
    - No --reload in production.

  * Any other deployment-related items
    - Health check endpoint (e.g. GET /health or /ready) for orchestrators.
    - Configuration via environment (e.g. DB_DSN, LOG_LEVEL); no secrets in code.
    - Optional: docker-compose or example run script for local/production-like runs.


SCALABILITY CONSIDERATIONS
--------------------------

Maintain a file named SCALABILITY.md that addresses:

  * High-volume logging: if logging every request to the DB is too expensive, propose alternatives (background tasks, queues, batching, external observability/logging).
  * Multi-instance deployment: required architecture changes, shared vs externalized dependencies, risks (race conditions, consistency, contention).
  * Traffic spikes: design choices to avoid downtime (caching, rate limiting, async DB access, optimized pooling, queue-based or async logging).


TESTING
-------

* Automated test suite required.
* Cover all features with unit and integration tests.
* Use fixtures for DB and environment setup/teardown.
* Test for concurrency, error handling, and edge cases.
* Include tests for logging, rate limiting, and health checks.
* Tests must run via a single command (e.g. `pytest`).


DELIVERABLES
------------

  * Complete backend source code
  * Alembic migration files
  * Dependency manifest (pyproject.toml)
  * SCALABILITY.md
  * Optimized Dockerfile and production uvicorn (or Gunicorn+Uvicorn) setup
  * Full tests
  * Admin CLI module for top-urls


NON-GOALS
---------

  * No frontend/UI required
  * No authentication/authorization in this spec (can be added later for admin)
  * No analytics beyond basic visit counting


QUALITY EXPECTATIONS
--------------------

  * Clear project structure
  * Modular, readable code
  * Correct and idiomatic use of FastAPI and SQLAlchemy/SQLModel
  * Reasonable defaults for production (pooling, no reload, health check)

This specification is the single source of truth for implementation.
