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
