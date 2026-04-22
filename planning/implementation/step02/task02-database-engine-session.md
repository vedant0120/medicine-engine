# Task: Database Engine + Session Factory

## Description
Create the async SQLAlchemy engine, session factory, and declarative base in `app/models/database.py`. Add a FastAPI dependency `get_db` in `app/dependencies.py` that yields async sessions. Update `app/main.py` with a lifespan handler that disposes the engine on shutdown.

## Background
Every ORM model and database query in the application depends on a shared async engine and session factory. FastAPI's lifespan context manager is the recommended pattern for managing startup/shutdown resources. The `get_db` dependency ensures each request gets its own session with proper commit/rollback semantics, and the session is closed when the request completes.

## Technical Requirements
1. Create `backend/app/models/__init__.py` (empty initially, wired in Task 7).
2. Create `backend/app/models/database.py` containing:
   - `engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)` — imported from `app.config`.
   - `async_session_factory = async_sessionmaker(engine, expire_on_commit=False)` using `sqlalchemy.ext.asyncio.async_sessionmaker`.
   - `class Base(DeclarativeBase): pass` using `sqlalchemy.orm.DeclarativeBase`.
3. Create `backend/app/dependencies.py` containing:
   - `async def get_db() -> AsyncGenerator[AsyncSession, None]` that yields a session from `async_session_factory` and closes it in a `finally` block.
4. Update `backend/app/main.py`:
   - Import `engine` from `app.models.database`.
   - Add an `async def lifespan(app: FastAPI)` context manager that yields and then calls `await engine.dispose()`.
   - Pass `lifespan=lifespan` to the `FastAPI()` constructor.
   - Preserve the existing `/health` endpoint.
5. Create `backend/tests/test_database.py` with:
   - A test that verifies `Base` is a `DeclarativeBase` subclass.
   - A test that verifies `get_db` yields an `AsyncSession` (mock the session factory).

## Dependencies
- Task 1 (Pydantic Settings + Config) — `app.config.settings` must exist.

## Implementation Approach

### Files to create / modify
| Action | Path |
|--------|------|
| Create | `backend/app/models/__init__.py` |
| Create | `backend/app/models/database.py` |
| Create | `backend/app/dependencies.py` |
| Modify | `backend/app/main.py` |
| Create | `backend/tests/test_database.py` |

### Code patterns

#### `app/models/database.py`
```python
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import DeclarativeBase
from app.config import settings

engine = create_async_engine(settings.DATABASE_URL, echo=settings.DEBUG)
async_session_factory = async_sessionmaker(engine, expire_on_commit=False)

class Base(DeclarativeBase):
    pass
```

#### `app/dependencies.py`
```python
from collections.abc import AsyncGenerator
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.database import async_session_factory

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session_factory() as session:
        yield session
```

#### `app/main.py` lifespan addition
```python
from contextlib import asynccontextmanager
from fastapi import FastAPI
from app.models.database import engine

@asynccontextmanager
async def lifespan(app: FastAPI):
    yield
    await engine.dispose()

app = FastAPI(title="Medicine Price Comparison Engine", lifespan=lifespan)

@app.get("/health")
async def health():
    return {"status": "ok"}
```

#### `tests/test_database.py`
```python
from unittest.mock import AsyncMock, patch
from sqlalchemy.orm import DeclarativeBase
from app.models.database import Base

def test_base_is_declarative():
    assert issubclass(Base, DeclarativeBase)

@pytest.mark.asyncio
async def test_get_db_yields_session():
    mock_session = AsyncMock()
    with patch("app.dependencies.async_session_factory") as mock_factory:
        mock_factory.return_value.__aenter__ = AsyncMock(return_value=mock_session)
        mock_factory.return_value.__aexit__ = AsyncMock(return_value=False)
        from app.dependencies import get_db
        gen = get_db()
        session = await gen.__anext__()
        assert session is mock_session
```

## Acceptance Criteria

### Scenario: Engine created from config
**Given** `app.config.settings.DATABASE_URL` is set
**When** `app.models.database` is imported
**Then** `engine` is an `AsyncEngine` instance pointing at the configured URL

### Scenario: Session dependency yields and closes
**Given** a FastAPI route depends on `get_db`
**When** the route is invoked
**Then** an `AsyncSession` is yielded and closed after the response completes

### Scenario: Lifespan disposes engine on shutdown
**Given** the FastAPI app is running with the lifespan handler
**When** the app shuts down
**Then** `engine.dispose()` is awaited, releasing all connections

### Scenario: Health endpoint still works
**Given** the updated `app/main.py`
**When** `GET /health` is called
**Then** the response is `{"status": "ok"}` with HTTP 200

### Scenario: Unit tests pass
**Given** `backend/tests/test_database.py`
**When** `pytest backend/tests/test_database.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Medium
- **Labels**: backend, database, sqlalchemy, step-02
- **Required Skills**: Python, SQLAlchemy async, FastAPI lifespan, pytest
