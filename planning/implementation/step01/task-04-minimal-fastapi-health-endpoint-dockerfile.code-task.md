# Task: Minimal FastAPI App with Health Endpoint + Dockerfile

## Description
Create a minimal FastAPI application with a `/health` endpoint that verifies connectivity to PostgreSQL, Redis, and Typesense. Build a multi-stage Dockerfile for the backend service targeting arm64. Include a unit test for the health endpoint using `httpx.AsyncClient` with `ASGITransport`.

## Background
The FastAPI backend is the core application server for the Medicine Price Comparison Engine. In Step 1, only the health endpoint is needed — it serves as a smoke test to confirm the entire Docker Compose stack is wired correctly. The health endpoint checks that the app can reach all dependent services (db, redis, typesense). The full application (models, routes, scrapers) will be built in Step 2. The Dockerfile must produce a lean arm64-compatible image.

## Technical Requirements
1. Create `backend/app/main.py` with a FastAPI app instance and `/health` endpoint
2. Health endpoint returns `{"status": "ok"}` with HTTP 200 when all services are reachable
3. Health endpoint returns `{"status": "degraded", "details": {...}}` with HTTP 503 when any service is unreachable
4. Create `backend/app/__init__.py` (empty)
5. Create `backend/requirements.txt` with minimal dependencies: `fastapi`, `uvicorn[standard]`, `httpx`, `redis`, `asyncpg`
6. Create `backend/Dockerfile` — multi-stage build, Python 3.12 slim base, arm64-compatible
7. Create `backend/tests/__init__.py` (empty)
8. Create `backend/tests/test_health.py` — unit test using `httpx.AsyncClient` + `ASGITransport`
9. The app reads config from environment variables with sensible defaults for local dev
10. Uvicorn entrypoint: `uvicorn app.main:app --host 0.0.0.0 --port 8000`

## Dependencies
- Task 02: Docker Compose Stack Definition (backend service definition references this Dockerfile)
- Task 05: Project Scaffolding (directory structure must exist)

## Implementation Approach

### Create file: `medicine-engine/backend/app/__init__.py`

```python
```

### Create file: `medicine-engine/backend/app/main.py`

```python
import os

import asyncpg
import httpx
import redis.asyncio as redis
from fastapi import FastAPI
from fastapi.responses import JSONResponse

app = FastAPI(title="Medicine Price Comparison Engine")


async def _check_postgres() -> bool:
    try:
        conn = await asyncpg.connect(os.getenv(
            "DATABASE_URL",
            "postgresql://medicine:medicine@localhost:5432/medicine_db",
        ).replace("+asyncpg", ""))
        await conn.execute("SELECT 1")
        await conn.close()
        return True
    except Exception:
        return False


async def _check_redis() -> bool:
    try:
        r = redis.from_url(os.getenv("REDIS_URL", "redis://localhost:6379/0"))
        await r.ping()
        await r.aclose()
        return True
    except Exception:
        return False


async def _check_typesense() -> bool:
    try:
        host = os.getenv("TYPESENSE_HOST", "localhost")
        port = os.getenv("TYPESENSE_PORT", "8108")
        async with httpx.AsyncClient() as client:
            resp = await client.get(f"http://{host}:{port}/health", timeout=5)
            return resp.status_code == 200
    except Exception:
        return False


@app.get("/health")
async def health():
    checks = {
        "postgres": await _check_postgres(),
        "redis": await _check_redis(),
        "typesense": await _check_typesense(),
    }
    all_ok = all(checks.values())
    return JSONResponse(
        status_code=200 if all_ok else 503,
        content={
            "status": "ok" if all_ok else "degraded",
            "details": checks,
        },
    )
```

### Create file: `medicine-engine/backend/requirements.txt`

```
fastapi>=0.115,<1
uvicorn[standard]>=0.30,<1
httpx>=0.27,<1
redis>=5.0,<6
asyncpg>=0.30,<1
pytest>=8,<9
pytest-asyncio>=0.24,<1
```

### Create file: `medicine-engine/backend/Dockerfile`

```dockerfile
FROM python:3.12-slim AS base

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Create file: `medicine-engine/backend/tests/__init__.py`

```python
```

### Create file: `medicine-engine/backend/tests/test_health.py`

```python
from unittest.mock import AsyncMock, patch

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_health_all_ok():
    with (
        patch("app.main._check_postgres", new_callable=AsyncMock, return_value=True),
        patch("app.main._check_redis", new_callable=AsyncMock, return_value=True),
        patch("app.main._check_typesense", new_callable=AsyncMock, return_value=True),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")
        assert resp.status_code == 200
        body = resp.json()
        assert body["status"] == "ok"
        assert body["details"]["postgres"] is True
        assert body["details"]["redis"] is True
        assert body["details"]["typesense"] is True


@pytest.mark.anyio
async def test_health_degraded_when_service_down():
    with (
        patch("app.main._check_postgres", new_callable=AsyncMock, return_value=True),
        patch("app.main._check_redis", new_callable=AsyncMock, return_value=False),
        patch("app.main._check_typesense", new_callable=AsyncMock, return_value=True),
    ):
        async with AsyncClient(
            transport=ASGITransport(app=app), base_url="http://test"
        ) as client:
            resp = await client.get("/health")
        assert resp.status_code == 503
        body = resp.json()
        assert body["status"] == "degraded"
        assert body["details"]["redis"] is False
```

### Run tests locally

```bash
cd backend
pip install -r requirements.txt
pytest tests/test_health.py -v
```

## Acceptance Criteria

### Scenario: Health endpoint returns OK when all services are up
**Given** the FastAPI app is running and all dependent services (postgres, redis, typesense) are reachable
**When** sending `GET /health`
**Then** the response is HTTP 200 with body `{"status": "ok", "details": {"postgres": true, "redis": true, "typesense": true}}`

### Scenario: Health endpoint returns degraded when a service is down
**Given** the FastAPI app is running but Redis is unreachable
**When** sending `GET /health`
**Then** the response is HTTP 503 with body containing `"status": "degraded"` and `"redis": false`

### Scenario: Docker image builds successfully on arm64
**Given** the Dockerfile and requirements.txt exist in `backend/`
**When** running `docker build -t medicine-backend ./backend`
**Then** the image builds without errors and is tagged `medicine-backend`

### Scenario: Unit tests pass
**Given** the test file `backend/tests/test_health.py` exists and dependencies are installed
**When** running `pytest backend/tests/test_health.py -v`
**Then** both `test_health_all_ok` and `test_health_degraded_when_service_down` pass

## Metadata
- **Complexity**: Medium
- **Labels**: fastapi, backend, docker, health-check, testing, step-01
- **Required Skills**: Python, FastAPI, Docker, pytest, async programming
