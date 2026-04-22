# Task: Pydantic Settings + Config

## Description
Create `app/config.py` using Pydantic Settings to load all environment-driven configuration (DATABASE_URL, REDIS_URL, Typesense connection details) with sensible defaults for local development. Update `requirements.txt` with the new backend dependencies required for async SQLAlchemy, Alembic, and settings management.

## Background
The Medicine Price Comparison Engine backend needs a centralized, type-safe configuration layer before any database or service integration can proceed. Pydantic Settings provides automatic env-var loading, `.env` file support, and validation — ensuring misconfiguration is caught at startup rather than at runtime. This config module becomes the single source of truth consumed by the database engine, Redis client, Typesense client, and Alembic.

## Technical Requirements
1. Create `backend/app/config.py` with a `Settings` class inheriting from `pydantic_settings.BaseSettings`.
2. Define fields with types and defaults:
   - `DATABASE_URL: str` — default `"postgresql+asyncpg://postgres:postgres@localhost:5432/medicine_engine"`
   - `REDIS_URL: str` — default `"redis://localhost:6379/0"`
   - `TYPESENSE_HOST: str` — default `"localhost"`
   - `TYPESENSE_PORT: int` — default `8108`
   - `TYPESENSE_API_KEY: str` — default `"xyz"` (local dev placeholder)
   - `DEBUG: bool` — default `False`
3. Configure `model_config` with `env_file = ".env"` and `env_file_encoding = "utf-8"`.
4. Export a module-level `settings = Settings()` singleton for import convenience.
5. Update `backend/requirements.txt` to add (pinned to compatible ranges):
   - `sqlalchemy[asyncio]>=2.0,<2.1`
   - `asyncpg>=0.29,<0.30`
   - `alembic>=1.13,<1.14`
   - `pydantic-settings>=2.1,<3`
6. Create `backend/tests/test_config.py` with a unit test that:
   - Sets env vars via `monkeypatch`, instantiates `Settings`, and asserts values match.
   - Verifies default values load when no env vars are set (using a fresh `Settings` instance with explicit constructor defaults or `_env_file=None`).

## Dependencies
- None — this is the first task in Step 2.

## Implementation Approach

### Files to create / modify
| Action | Path |
|--------|------|
| Create | `backend/app/config.py` |
| Modify | `backend/requirements.txt` |
| Create | `backend/tests/__init__.py` (if missing) |
| Create | `backend/tests/test_config.py` |

### Code patterns
- Use `pydantic_settings.BaseSettings` with `model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")`.
- Singleton pattern: `settings = Settings()` at module level.
- Test uses `monkeypatch.setenv` to override env vars and instantiates `Settings` directly (bypassing the module-level singleton).

### Example skeleton — `app/config.py`
```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    DATABASE_URL: str = "postgresql+asyncpg://postgres:postgres@localhost:5432/medicine_engine"
    REDIS_URL: str = "redis://localhost:6379/0"
    TYPESENSE_HOST: str = "localhost"
    TYPESENSE_PORT: int = 8108
    TYPESENSE_API_KEY: str = "xyz"
    DEBUG: bool = False

settings = Settings()
```

### Example test — `tests/test_config.py`
```python
import os
from app.config import Settings

def test_settings_from_env(monkeypatch):
    monkeypatch.setenv("DATABASE_URL", "postgresql+asyncpg://u:p@db:5432/test")
    monkeypatch.setenv("TYPESENSE_PORT", "9999")
    s = Settings(_env_file=None)
    assert s.DATABASE_URL == "postgresql+asyncpg://u:p@db:5432/test"
    assert s.TYPESENSE_PORT == 9999

def test_settings_defaults():
    s = Settings(_env_file=None, DATABASE_URL="postgresql+asyncpg://postgres:postgres@localhost:5432/medicine_engine")
    assert s.REDIS_URL == "redis://localhost:6379/0"
    assert s.DEBUG is False
```

## Acceptance Criteria

### Scenario: Config loads from environment variables
**Given** `DATABASE_URL` and `TYPESENSE_PORT` are set as environment variables
**When** a new `Settings()` instance is created
**Then** the instance fields reflect the env-var values with correct types (str, int)

### Scenario: Config falls back to defaults
**Given** no environment variables are set and no `.env` file exists
**When** a new `Settings()` instance is created
**Then** all fields contain their declared default values

### Scenario: Requirements file is updated
**Given** the existing `backend/requirements.txt`
**When** the file is reviewed after this task
**Then** it contains `sqlalchemy[asyncio]`, `asyncpg`, `alembic`, and `pydantic-settings` with version pins

### Scenario: Unit tests pass
**Given** the test file `backend/tests/test_config.py`
**When** `pytest backend/tests/test_config.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Low
- **Labels**: backend, config, step-02
- **Required Skills**: Python, Pydantic Settings, pytest
