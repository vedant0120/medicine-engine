import os
from contextlib import asynccontextmanager

import asyncpg
import httpx
import redis.asyncio as redis
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.models.database import engine
from app.routers.search import router as search_router
from app.routers.drugs import router as drugs_router
from app.routers.pharmacies import router as pharmacies_router
from app.routers.auth import router as auth_router
from app.routers.webhooks import router as webhooks_router
from app.routers.users import router as users_router
from app.routers.affiliate import router as affiliate_router
from app.routers.admin import router as admin_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()


app = FastAPI(title="Medicine Price Comparison Engine", lifespan=lifespan)
app.include_router(search_router)
app.include_router(drugs_router)
app.include_router(pharmacies_router)
app.include_router(auth_router)
app.include_router(webhooks_router)
app.include_router(users_router)
app.include_router(affiliate_router)
app.include_router(admin_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://medcompare.in", "https://www.medcompare.in", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)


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
