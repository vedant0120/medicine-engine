# Task: Alembic Setup + Initial Migration

## Description
Initialize Alembic for async SQLAlchemy, configure `env.py` to use the async engine, and create the initial migration `001_initial_schema.py` that creates all 13 tables, enables the TimescaleDB extension, converts `price_history` to a hypertable with 7-day chunks, adds a 90-day retention policy, and creates a `price_history_daily` continuous aggregate with hourly refresh. Include an integration test that verifies all tables exist after migration.

## Background
Alembic manages database schema versioning. Since the project uses async SQLAlchemy, `env.py` must be configured with `run_async` and `connectable` from the async engine. The initial migration is comprehensive — it creates the entire schema in one shot so that `alembic upgrade head` on a fresh PostgreSQL+TimescaleDB instance produces a fully functional database. The TimescaleDB-specific operations (hypertable creation, retention policy, continuous aggregate) are executed as raw SQL within the migration since Alembic has no native TimescaleDB support.

## Technical Requirements
1. Run `alembic init backend/alembic` (or manually create the directory structure):
   - `backend/alembic.ini` — set `sqlalchemy.url` to empty (overridden by env.py).
   - `backend/alembic/env.py` — async-aware configuration.
   - `backend/alembic/versions/` — migration scripts directory.
   - `backend/alembic/script.py.mako` — template.

2. Configure `backend/alembic/env.py`:
   - Import `Base.metadata` from `app.models.database`.
   - Import all model modules so metadata is populated (from `app.models` import all).
   - Import `settings.DATABASE_URL` from `app.config`.
   - Override `config.set_main_option("sqlalchemy.url", ...)` with sync URL variant for offline mode.
   - Implement `run_async_migrations()` using `create_async_engine` and `async with connectable.connect()`.
   - Set `target_metadata = Base.metadata`.

3. Create `backend/alembic/versions/001_initial_schema.py`:
   - `revision = "001"`
   - `down_revision = None`
   - **upgrade():**
     a. `op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE")`
     b. Create all 13 tables using `op.create_table(...)` with proper columns, constraints, and indexes:
        - `drugs`, `drug_aliases`, `pharmacies`, `drug_prices`, `price_history`
        - `users`, `alerts`, `saved_medicines`, `family_members`, `family_medicines`
        - `razorpay_subscriptions`, `push_subscriptions`, `affiliate_clicks`
     c. Create indexes not defined inline (composite indexes, partial indexes).
     d. `op.execute("SELECT create_hypertable('price_history', 'recorded_at', chunk_time_interval => INTERVAL '7 days')")`
     e. `op.execute("SELECT add_retention_policy('price_history', INTERVAL '90 days')")`
     f. Create continuous aggregate:
        ```sql
        CREATE MATERIALIZED VIEW price_history_daily
        WITH (timescaledb.continuous) AS
        SELECT
            time_bucket('1 day', recorded_at) AS bucket,
            drug_id,
            pharmacy_id,
            AVG(price) AS avg_price,
            MIN(price) AS min_price,
            MAX(price) AS max_price
        FROM price_history
        GROUP BY bucket, drug_id, pharmacy_id
        WITH NO DATA;
        ```
     g. `op.execute("SELECT add_continuous_aggregate_policy('price_history_daily', start_offset => INTERVAL '3 days', end_offset => INTERVAL '1 hour', schedule_interval => INTERVAL '1 hour')")`
   - **downgrade():**
     a. Drop continuous aggregate: `DROP MATERIALIZED VIEW IF EXISTS price_history_daily`
     b. Remove retention policy: `SELECT remove_retention_policy('price_history', if_exists => true)`
     c. Drop all 13 tables in reverse dependency order.
     d. `op.execute("DROP EXTENSION IF EXISTS timescaledb CASCADE")`

4. Update `backend/alembic.ini`:
   - Set `script_location = alembic`
   - Leave `sqlalchemy.url` empty (env.py overrides it).

5. Create `backend/tests/test_migration.py` (integration test):
   - Requires a running PostgreSQL+TimescaleDB instance (skip if unavailable via `pytest.mark.skipif`).
   - Uses `alembic.command.upgrade(config, "head")` programmatically.
   - Queries `information_schema.tables` to verify all 13 tables exist.
   - Queries TimescaleDB catalog to verify `price_history` is a hypertable.
   - Runs `alembic.command.downgrade(config, "base")` and verifies tables are gone.

## Dependencies
- Task 1 (Config) — `settings.DATABASE_URL`.
- Task 2 (Database Engine) — `Base.metadata`, async engine.
- Tasks 3–5 (All ORM Models) — all models must be importable so metadata is complete.

## Implementation Approach

### Files to create / modify
| Action | Path |
|--------|------|
| Create | `backend/alembic.ini` |
| Create | `backend/alembic/env.py` |
| Create | `backend/alembic/script.py.mako` |
| Create | `backend/alembic/versions/001_initial_schema.py` |
| Create | `backend/tests/test_migration.py` |

### Code patterns

#### `alembic/env.py` (async pattern)
```python
import asyncio
from logging.config import fileConfig
from sqlalchemy.ext.asyncio import create_async_engine
from alembic import context
from app.config import settings
from app.models.database import Base
# Import all models to register metadata
from app.models import drug, user, pharmacy, subscription, push, affiliate  # noqa: F401

config = context.config
if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = Base.metadata

def run_migrations_offline():
    url = settings.DATABASE_URL.replace("+asyncpg", "")
    context.configure(url=url, target_metadata=target_metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()

def do_run_migrations(connection):
    context.configure(connection=connection, target_metadata=target_metadata)
    with context.begin_transaction():
        context.run_migrations()

async def run_async_migrations():
    connectable = create_async_engine(settings.DATABASE_URL)
    async with connectable.connect() as connection:
        await connection.run_sync(do_run_migrations)
    await connectable.dispose()

def run_migrations_online():
    asyncio.run(run_async_migrations())

if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
```

#### Migration table creation order
1. `drugs` (no FKs)
2. `pharmacies` (no FKs)
3. `users` (no FKs)
4. `drug_aliases` (FK → drugs)
5. `drug_prices` (FK → drugs, pharmacies)
6. `price_history` (FK → drugs, pharmacies)
7. `alerts` (FK → users, drugs)
8. `saved_medicines` (FK → users, drugs)
9. `family_members` (FK → users)
10. `family_medicines` (FK → family_members, drugs)
11. `razorpay_subscriptions` (FK → users)
12. `push_subscriptions` (FK → users)
13. `affiliate_clicks` (FK → users, drugs, pharmacies)

### Integration test pattern
```python
import pytest
from sqlalchemy import text, create_engine

EXPECTED_TABLES = {
    "drugs", "drug_aliases", "pharmacies", "drug_prices", "price_history",
    "users", "alerts", "saved_medicines", "family_members", "family_medicines",
    "razorpay_subscriptions", "push_subscriptions", "affiliate_clicks",
}

@pytest.mark.integration
def test_migration_creates_all_tables(alembic_config):
    from alembic import command
    command.upgrade(alembic_config, "head")
    engine = create_engine(sync_url)
    with engine.connect() as conn:
        result = conn.execute(text(
            "SELECT table_name FROM information_schema.tables WHERE table_schema = 'public'"
        ))
        tables = {row[0] for row in result}
    assert EXPECTED_TABLES.issubset(tables)
```

## Acceptance Criteria

### Scenario: Alembic upgrade creates all 13 tables
**Given** a fresh PostgreSQL+TimescaleDB database
**When** `alembic upgrade head` is run
**Then** all 13 tables exist in the `public` schema

### Scenario: price_history is a hypertable
**Given** `alembic upgrade head` has been run
**When** the TimescaleDB catalog is queried
**Then** `price_history` is listed as a hypertable with 7-day chunk interval

### Scenario: Retention policy is active
**Given** `alembic upgrade head` has been run
**When** `timescaledb_information.jobs` is queried
**Then** a retention policy for `price_history` with 90-day interval exists

### Scenario: Continuous aggregate exists
**Given** `alembic upgrade head` has been run
**When** `timescaledb_information.continuous_aggregates` is queried
**Then** `price_history_daily` exists with the expected columns (bucket, drug_id, pharmacy_id, avg_price, min_price, max_price)

### Scenario: Downgrade removes everything
**Given** `alembic upgrade head` has been run
**When** `alembic downgrade base` is run
**Then** all 13 tables, the continuous aggregate, and the TimescaleDB extension are removed

### Scenario: Integration test passes
**Given** a running PostgreSQL+TimescaleDB instance
**When** `pytest backend/tests/test_migration.py -m integration` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: High
- **Labels**: backend, alembic, migration, timescaledb, step-02
- **Required Skills**: Python, Alembic, SQLAlchemy async, TimescaleDB, PostgreSQL DDL, raw SQL
