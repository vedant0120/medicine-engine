# FastAPI + PostgreSQL + TimescaleDB

## Enable Extension
```sql
CREATE EXTENSION IF NOT EXISTS timescaledb;
```

## Create Hypertable (price_history)
```sql
-- After creating the table normally:
SELECT create_hypertable('price_history', by_range('time'));
```
Requires a `TIMESTAMPTZ NOT NULL` column. Partitions data into time-based chunks automatically.

## SQLAlchemy Async Setup
```python
# db.py
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession

DATABASE_URL = "postgresql+asyncpg://user:pass@localhost:5432/dbname"

engine = create_async_engine(
    DATABASE_URL,
    pool_size=20,
    max_overflow=10,
    pool_pre_ping=True,
    pool_recycle=3600,
)
async_session = async_sessionmaker(engine, expire_on_commit=False)

async def get_session() -> AsyncSession:
    async with async_session() as session:
        yield session
```

```python
# main.py
from contextlib import asynccontextmanager

@asynccontextmanager
async def lifespan(app):
    yield
    await engine.dispose()

app = FastAPI(lifespan=lifespan)
```

Key rules:
- `expire_on_commit=False` — avoids lazy-load errors after commit
- One `AsyncSession` per request via `Depends(get_session)`
- Never share `AsyncSession` across concurrent tasks
- Always `await engine.dispose()` on shutdown

## Alembic Migration with TimescaleDB
```python
def upgrade():
    op.create_table('price_history',
        sa.Column('time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('drug_id', postgresql.UUID(), nullable=False),
        sa.Column('pharmacy_id', postgresql.UUID(), nullable=False),
        sa.Column('price', sa.Numeric(10, 2), nullable=False),
        sa.Column('mrp', sa.Numeric(10, 2)),
    )
    # Must call after table creation
    op.execute("SELECT create_hypertable('price_history', by_range('time'))")

def downgrade():
    op.drop_table('price_history')
```

## Continuous Aggregate (Daily Price Average)
```sql
CREATE MATERIALIZED VIEW price_daily_avg
WITH (timescaledb.continuous) AS
SELECT
    drug_id,
    pharmacy_id,
    time_bucket(INTERVAL '1 day', time) AS bucket,
    AVG(price)  AS avg_price,
    MAX(price)  AS max_price,
    MIN(price)  AS min_price
FROM price_history
GROUP BY drug_id, pharmacy_id, bucket
WITH NO DATA;

SELECT add_continuous_aggregate_policy('price_daily_avg',
    start_offset      => INTERVAL '1 month',
    end_offset        => INTERVAL '1 hour',
    schedule_interval => INTERVAL '1 hour');
```

## Data Retention Policy
```sql
-- Auto-drop chunks older than 90 days
SELECT add_retention_policy('price_history', INTERVAL '90 days');
```
Drops entire chunks (not rows) — very efficient. Runs automatically via background scheduler.

## Sources
- https://docs.timescale.com/
- https://docs.sqlalchemy.org/en/20/orm/extensions/asyncio.html
- https://fastapi.tiangolo.com/tutorial/sql-databases/
