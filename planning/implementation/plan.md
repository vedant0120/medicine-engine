# Medicine Price Comparison Engine — Implementation Plan

*Version 1.0 | April 2026*

---

## Checklist

- [ ] Step 1: Oracle Cloud ARM VM provisioning + Docker Compose base stack
- [ ] Step 2: FastAPI project scaffold — project structure, DB connection, Alembic migrations
- [ ] Step 3: Drug database bootstrap — ingest Indian Medicine Dataset + NPPA ceiling prices
- [ ] Step 4: Typesense setup + drug search API — index drugs, search + autocomplete endpoints
- [ ] Step 5: Next.js frontend scaffold + search UI — Vercel deploy, Cloudflare DNS, live search
- [ ] Step 6: Drug name normalization engine — 6-step pipeline, drug_aliases table
- [ ] Step 7: Scraping pipeline — GitHub Actions cron, Scrapy spiders, price ingestion
- [ ] Step 8: Price comparison API + UI — prices, alternatives, price history endpoints + frontend
- [ ] Step 9: Pharmacy locator — Google Maps Places API, nearby endpoint, map UI
- [ ] Step 10: Authentication — email/password + Google OAuth, JWT, protected routes
- [ ] Step 11: Subscription & billing — Razorpay plans, webhook handler, tier enforcement
- [ ] Step 12: Price alerts — alert CRUD, evaluation job, email + push notifications
- [ ] Step 13: PWA + push notifications — service worker, Web Push, offline caching
- [ ] Step 14: Saved medicines + family profiles — saved medicines API, family management
- [ ] Step 15: Affiliate link tracking — click tracking, URL generation, analytics
- [ ] Step 16: Admin dashboard — scraper health, data freshness, normalization review queue
- [ ] Step 17: E2E test suite — Playwright tests for all critical flows
- [ ] Step 18: Production hardening — rate limiting, CORS, security headers, backups, monitoring

---

## Checkpoint Instructions

After completing every step, perform **both** checkpoint types:

### Notes Checkpoint

Create a file at `medicine-engine/planning/implementation/checkpoint-step-N-complete.md`:

```markdown
# Checkpoint: Step N Complete

## Status
Step N Complete — [step title]

## Completed Work Summary
- [bullet list of what was built]

## Technical Decisions Made
- [key decisions and rationale]

## Test Results
- Unit tests: X passing
- Integration tests: X passing
- Manual verification: [description]

## Next Step Objectives
- [what Step N+1 will accomplish]

## Files Created/Modified
- `path/to/file1.py` — [description]
- `path/to/file2.tsx` — [description]

## How to Continue
1. [specific command to run]
2. [next action to take]
```

### Git Checkpoint

```bash
git add src/ tests/ e2e/ public/ app/ components/
git commit -m "feat: [description]

- [achievement 1]
- [achievement 2]

Completes Step N of implementation plan"
```

**Do NOT commit** `medicine-engine/planning/` or build artifacts.

---

## Steps

---

### Step 1: Oracle Cloud ARM VM Provisioning + Docker Compose Base Stack

**Objective:** Provision the production server and bring up the core infrastructure services (PostgreSQL + TimescaleDB, Redis, Typesense) via Docker Compose. By the end, all services are running and health-checkable on the VM.

**Implementation Guidance:**

1. **Oracle Cloud account setup:**
   - Create account at `https://cloud.oracle.com` with home region `ap-mumbai-1`
   - Upgrade to Pay-As-You-Go (prevents idle VM reclamation — no charges within Always Free limits)
   - Generate SSH key pair: `ssh-keygen -t ed25519 -f ~/.ssh/oracle_medcompare`

2. **Create ARM VM via OCI Console:**
   - Shape: `VM.Standard.A1.Flex` — 4 OCPU, 24 GB RAM
   - Image: Canonical Ubuntu 22.04 (aarch64)
   - Boot volume: 200 GB
   - VCN: Create new VCN with public subnet
   - Security List ingress rules: TCP 22 (SSH), TCP 80 (HTTP), TCP 443 (HTTPS)
   - Upload SSH public key

3. **VM initial setup** — SSH in and run:
   ```bash
   ssh -i ~/.ssh/oracle_medcompare ubuntu@<VM_PUBLIC_IP>
   sudo apt update && sudo apt upgrade -y
   curl -fsSL https://get.docker.com | sh
   sudo usermod -aG docker ubuntu
   sudo apt install docker-compose-plugin -y
   mkdir -p /home/ubuntu/medcompare
   ```

4. **Create project structure on local machine:**
   ```
   medicine-engine/
   ├── backend/
   │   ├── Dockerfile
   │   └── requirements.txt
   ├── docker-compose.yml
   ├── nginx/
   │   └── nginx.conf
   ├── .env.example
   └── .gitignore
   ```

5. **`docker-compose.yml`** — Define all services:
   - `postgres`: `timescale/timescaledb:latest-pg16` with healthcheck (`pg_isready`), volume `pgdata`
   - `typesense`: `typesense/typesense:27.1` with healthcheck (`curl http://localhost:8108/health`), volume `tsdata`
   - `redis`: `redis:7-alpine` with healthcheck (`redis-cli ping`), volume `redisdata`
   - `nginx`: `nginx:alpine` exposing ports 80/443, depends on `fastapi`
   - `fastapi`: build from `./backend`, depends on postgres/redis/typesense with `condition: service_healthy`
   - All services on a shared Docker bridge network; only nginx exposed to host

6. **`nginx/nginx.conf`** — Reverse proxy config:
   - Listen on 443 with Cloudflare Origin Certificate (placeholder self-signed cert for now)
   - Proxy `/` to `http://fastapi:8000`
   - Security headers: `X-Frame-Options DENY`, `X-Content-Type-Options nosniff`
   - HTTP→HTTPS redirect on port 80

7. **`.env.example`** — Document all required env vars:
   ```
   DB_PASSWORD=changeme
   TYPESENSE_API_KEY=changeme
   REDIS_URL=redis://redis:6379/0
   ```

8. **`.gitignore`** — Exclude `.env`, `*.pem`, `pgdata/`, `tsdata/`, `redisdata/`, `build/`, `node_modules/`, `__pycache__/`

9. **Minimal `backend/Dockerfile`:**
   ```dockerfile
   FROM python:3.12-slim-bookworm
   RUN apt-get update && apt-get install -y --no-install-recommends build-essential libpq-dev curl && rm -rf /var/lib/apt/lists/*
   WORKDIR /app
   COPY requirements.txt .
   RUN pip install --no-cache-dir -r requirements.txt
   COPY . .
   CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
   ```

10. **Minimal `backend/requirements.txt`:**
    ```
    fastapi==0.115.0
    uvicorn[standard]==0.30.0
    ```

11. **Minimal `backend/app/main.py`** — Health endpoint:
    ```python
    from fastapi import FastAPI
    app = FastAPI(title="MedCompare API", version="0.1.0")

    @app.get("/health")
    async def health():
        return {"status": "ok"}
    ```

**Tests:**
- `tests/test_health.py` — Verify `GET /health` returns `{"status": "ok"}` using `httpx.AsyncClient` + `ASGITransport`
- Manual: `docker compose up -d` → verify all 4 services healthy via `docker compose ps`
- Manual: `curl http://localhost/health` returns 200 through nginx

**Integration:**
This is the foundation step. No prior steps to integrate with.

**Demo:**
- SSH into VM, run `docker compose ps` — all services show "healthy"
- `curl https://api.medcompare.in/health` returns `{"status": "ok"}` (once DNS is configured; for now, test via IP)
- `docker compose exec postgres psql -U medcompare -c "SELECT version();"` shows PostgreSQL 16
- `docker compose exec postgres psql -U medcompare -c "SELECT extversion FROM pg_extension WHERE extname='timescaledb';"` shows TimescaleDB version
- `curl http://localhost:8108/health` (from within VM) shows Typesense healthy
- `docker compose exec redis redis-cli ping` returns `PONG`

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-1-complete.md`
- Git:
  ```bash
  git add backend/ docker-compose.yml nginx/ .env.example .gitignore tests/
  git commit -m "feat(infra): Add Docker Compose stack with PostgreSQL, TimescaleDB, Redis, Typesense

  - Oracle Cloud ARM VM provisioned (4 OCPU, 24 GB RAM, ap-mumbai-1)
  - Docker Compose with healthchecks for all services
  - Nginx reverse proxy with security headers
  - FastAPI health endpoint at GET /health
  - All services verified healthy

  Completes Step 1 of implementation plan"
  ```

---

### Step 2: FastAPI Project Scaffold — DB Connection, Models, Alembic Migrations

**Objective:** Build the full backend project structure with async SQLAlchemy, define all ORM models matching the design's data model, and create Alembic migrations including the TimescaleDB hypertable, retention policy, and continuous aggregate. By the end, `alembic upgrade head` creates all 13 tables on a running PostgreSQL instance.

**Implementation Guidance:**

1. **Update `backend/requirements.txt`:**
   ```
   fastapi==0.115.0
   uvicorn[standard]==0.30.0
   sqlalchemy[asyncio]==2.0.30
   asyncpg==0.29.0
   alembic==1.13.1
   pydantic-settings==2.3.0
   python-dotenv==1.0.1
   ```

2. **Create backend module structure:**
   ```
   backend/app/
   ├── __init__.py
   ├── main.py              # FastAPI app factory with lifespan
   ├── config.py             # Pydantic Settings loading from env
   ├── dependencies.py       # get_db dependency
   ├── models/
   │   ├── __init__.py
   │   ├── database.py       # AsyncEngine, async_session_factory, Base
   │   ├── drug.py           # Drug, DrugAlias, DrugPrice, PriceHistory
   │   ├── user.py           # User, Alert, SavedMedicine, FamilyMember, FamilyMedicine
   │   ├── pharmacy.py       # Pharmacy
   │   ├── subscription.py   # RazorpaySubscription
   │   ├── push.py           # PushSubscription
   │   └── affiliate.py      # AffiliateClick
   ├── schemas/
   │   ├── __init__.py
   │   └── common.py         # ErrorResponse, PaginatedResponse
   ├── routers/
   │   └── __init__.py
   ├── services/
   │   └── __init__.py
   ├── repositories/
   │   └── __init__.py
   └── utils/
       └── __init__.py
   ```

3. **`app/config.py`** — Pydantic Settings:
   ```python
   from pydantic_settings import BaseSettings

   class Settings(BaseSettings):
       database_url: str
       redis_url: str = "redis://redis:6379/0"
       typesense_host: str = "typesense"
       typesense_port: int = 8108
       typesense_api_key: str
       frontend_url: str = "https://medcompare.in"

       class Config:
           env_file = ".env"

   settings = Settings()
   ```

4. **`app/models/database.py`** — Async engine + session factory:
   ```python
   from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker
   from sqlalchemy.orm import DeclarativeBase

   class Base(DeclarativeBase):
       pass

   engine = create_async_engine(settings.database_url, pool_size=20, max_overflow=10, pool_pre_ping=True)
   async_session_factory = async_sessionmaker(engine, expire_on_commit=False)
   ```

5. **ORM Models** — Implement all 13 tables from the design document (Section 5.2):
   - `models/drug.py`: `Drug` (UUID PK, canonical_name, brand_name, salt_composition, dosage_form, strength, manufacturer, is_generic, dpco_scheduled, nppa_ceiling_price, rxnorm_cui, needs_review, timestamps), `DrugAlias` (drug_id FK, alias_name, source), `DrugPrice` (drug_id FK, pharmacy_id FK, price, mrp, discount_pct, in_stock, source_url, normalization_confidence, scraped_at, UNIQUE on drug_id+pharmacy_id), `PriceHistory` (drug_id FK, pharmacy_id FK, price, mrp, recorded_at — no PK, will become hypertable)
   - `models/pharmacy.py`: `Pharmacy` (name, type CHECK in online/offline/government, website_url, affiliate_url_tmpl, commission_type, commission_value, logo_url, is_active)
   - `models/user.py`: `User` (email UNIQUE, name, auth_provider CHECK email/google, password_hash nullable, subscription_tier CHECK free/plus/family, subscription_expiry), `Alert` (user_id FK, drug_id FK, target_price, channel CHECK email/push/both, is_active, last_triggered_at), `SavedMedicine` (user_id FK, drug_id FK, label, UNIQUE user_id+drug_id), `FamilyMember` (user_id FK, name, relationship), `FamilyMedicine` (family_member_id FK, drug_id FK, label, UNIQUE family_member_id+drug_id)
   - `models/subscription.py`: `RazorpaySubscription` (user_id FK, razorpay_subscription_id UNIQUE, razorpay_plan_id, tier, status, current_start, current_end)
   - `models/push.py`: `PushSubscription` (user_id FK, endpoint UNIQUE, p256dh, auth)
   - `models/affiliate.py`: `AffiliateClick` (user_id FK nullable, drug_id FK, pharmacy_id FK, clicked_at)
   - All UUIDs use `sqlalchemy.dialects.postgresql.UUID` with `server_default=text("gen_random_uuid()")`
   - All timestamps use `TIMESTAMPTZ` with `server_default=text("now()")`

6. **`app/dependencies.py`** — DB session dependency:
   ```python
   from collections.abc import AsyncGenerator
   from sqlalchemy.ext.asyncio import AsyncSession

   async def get_db() -> AsyncGenerator[AsyncSession, None]:
       async with async_session_factory() as session:
           yield session
   ```

7. **`app/main.py`** — Update with lifespan for engine disposal:
   ```python
   from contextlib import asynccontextmanager

   @asynccontextmanager
   async def lifespan(app: FastAPI):
       yield
       await engine.dispose()

   app = FastAPI(title="MedCompare API", version="0.1.0", lifespan=lifespan)
   ```

8. **Alembic setup:**
   ```bash
   cd backend
   alembic init alembic
   ```
   - Edit `alembic/env.py`: configure async engine, import `Base.metadata` from `app.models.database`, import all model modules so metadata is populated
   - Edit `alembic.ini`: set `sqlalchemy.url` to use env var

9. **Create initial migration `alembic/versions/001_initial_schema.py`:**
   - Use `op.execute("CREATE EXTENSION IF NOT EXISTS timescaledb CASCADE;")` at the top
   - Create all 13 tables with proper indexes as specified in design Section 5.2
   - After creating `price_history` table:
     ```python
     op.execute("SELECT create_hypertable('price_history', 'recorded_at', chunk_time_interval => INTERVAL '7 days');")
     op.execute("SELECT add_retention_policy('price_history', INTERVAL '90 days');")
     ```
   - Create continuous aggregate `price_history_daily`:
     ```python
     op.execute("""
         CREATE MATERIALIZED VIEW price_history_daily
         WITH (timescaledb.continuous) AS
         SELECT drug_id, pharmacy_id,
                time_bucket('1 day', recorded_at) AS day,
                AVG(price) AS avg_price, MIN(price) AS min_price, MAX(price) AS max_price
         FROM price_history
         GROUP BY drug_id, pharmacy_id, time_bucket('1 day', recorded_at);
     """)
     op.execute("""
         SELECT add_continuous_aggregate_policy('price_history_daily',
             start_offset => INTERVAL '3 days',
             end_offset => INTERVAL '1 hour',
             schedule_interval => INTERVAL '1 hour');
     """)
     ```
   - Downgrade: drop all in reverse dependency order

10. **`app/schemas/common.py`** — Shared Pydantic schemas:
    ```python
    from pydantic import BaseModel

    class ErrorDetail(BaseModel):
        code: str
        message: str
        status: int
        details: dict = {}

    class ErrorResponse(BaseModel):
        error: ErrorDetail
    ```

**Tests:**
- `tests/unit/test_models.py` — Verify all ORM models can be instantiated with valid data, verify required fields raise on None
- `tests/unit/test_config.py` — Verify `Settings` loads from env vars, verify defaults
- `tests/integration/test_migrations.py` — Run `alembic upgrade head` against a test PostgreSQL+TimescaleDB container, verify all 13 tables exist via `information_schema.tables`, verify `price_history` is a hypertable via `SELECT * FROM timescaledb_information.hypertables`, verify downgrade drops all tables cleanly

**Integration:**
Builds on Step 1's Docker Compose stack. The `fastapi` service now connects to `postgres` via `DATABASE_URL`. Run `docker compose exec fastapi alembic upgrade head` to apply migrations.

**Demo:**
- `docker compose up -d` — all services healthy
- `docker compose exec fastapi alembic upgrade head` — migration applies without errors
- `docker compose exec postgres psql -U medcompare -c "\dt"` — shows all 13 tables
- `docker compose exec postgres psql -U medcompare -c "SELECT hypertable_name FROM timescaledb_information.hypertables;"` — shows `price_history`
- `docker compose exec postgres psql -U medcompare -c "SELECT view_name FROM timescaledb_information.continuous_aggregates;"` — shows `price_history_daily`
- `GET /health` still returns 200

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-2-complete.md`
- Git:
  ```bash
  git add backend/ tests/
  git commit -m "feat(backend): Add SQLAlchemy models, Alembic migrations with TimescaleDB hypertable

  - 13 ORM models matching design data model
  - Async SQLAlchemy engine with connection pooling
  - Alembic migration with TimescaleDB extension, hypertable, retention policy
  - Continuous aggregate price_history_daily with hourly refresh
  - Pydantic Settings for configuration management

  Completes Step 2 of implementation plan"
  ```

---

### Step 3: Drug Database Bootstrap — Ingest Indian Medicine Dataset + NPPA Ceiling Prices

**Objective:** Load the initial drug catalog from the Indian Medicine Dataset CSV (~253K records) and NPPA ceiling price data into PostgreSQL. Build the drug catalog with salt composition mapping and DPCO scheduling flags. By the end, the `drugs` table contains 253K+ records queryable via SQL.

**Implementation Guidance:**

1. **Create bootstrap script directory:**
   ```
   backend/scrapers/bootstrap/
   ├── __init__.py
   ├── load_csv.py           # Indian Medicine Dataset CSV loader
   ├── load_nppa.py          # NPPA ceiling price loader
   └── data/
       └── .gitkeep          # CSV files downloaded here (gitignored)
   ```

2. **`backend/scrapers/bootstrap/load_csv.py`** — CSV ingestion script:
   - Download the Indian Medicine Dataset CSV (Kaggle: `shudhanshusingh/250k-medicines-usage-side-effects-and-substitutes` or similar)
   - Use `pandas` to read CSV, expected columns: `name`, `salt_composition` (called `composition` or `salt`), `price` (MRP), `manufacturer`, `type` (tablet/capsule/syrup etc.), `dosage_form`
   - Data cleaning pipeline:
     - Strip whitespace from all string columns
     - Normalize `dosage_form` to lowercase enum values: tablet, capsule, syrup, injection, cream, ointment, drops, powder, gel, solution, other
     - Extract `strength` from drug name using regex: `r'(\d+(?:\.\d+)?\s*(?:mg|ml|mcg|gm|g|iu|%)\b)'`
     - Set `is_generic = True` if manufacturer contains "Jan Aushadhi" or name matches salt composition closely
     - Deduplicate by `(canonical_name, dosage_form, strength, manufacturer)` — keep first occurrence
   - Batch insert using SQLAlchemy `insert().on_conflict_do_nothing()` in chunks of 5,000 rows
   - Log progress: `Loaded {n}/{total} drugs...`

3. **`backend/scrapers/bootstrap/load_nppa.py`** — NPPA ceiling price loader:
   - Source: NPPA publishes ceiling prices as Excel/PDF on `nppaindia.nic.in`
   - For bootstrap, use a pre-downloaded CSV of DPCO-scheduled drugs with columns: `drug_name`, `dosage_form`, `strength`, `ceiling_price`, `pack_size`
   - For each NPPA entry:
     - Attempt exact match against `drugs.canonical_name`
     - If no exact match, attempt fuzzy match using `rapidfuzz.fuzz.token_sort_ratio` with threshold 85
     - On match: update `drugs.dpco_scheduled = True`, `drugs.nppa_ceiling_price = ceiling_price`
     - On no match: log warning for manual review
   - Expected: ~743 DPCO-scheduled drugs matched

4. **Seed pharmacies** — Create `backend/scrapers/bootstrap/seed_pharmacies.py`:
   - Insert initial pharmacy records for known sources:
     ```python
     pharmacies = [
         {"name": "1mg", "type": "online", "website_url": "https://www.1mg.com", "is_active": True},
         {"name": "Netmeds", "type": "online", "website_url": "https://www.netmeds.com", "is_active": True},
         {"name": "Jan Aushadhi", "type": "government", "website_url": "https://janaushadhi.gov.in", "is_active": True},
         {"name": "PharmEasy", "type": "online", "website_url": "https://pharmeasy.in", "is_active": True},
         {"name": "Apollo Pharmacy", "type": "online", "website_url": "https://www.apollopharmacy.in", "is_active": True},
     ]
     ```

5. **Add dependencies to `requirements.txt`:**
   ```
   pandas==2.2.2
   rapidfuzz==3.9.0
   openpyxl==3.1.2
   ```

6. **Create CLI entry point** — `backend/app/cli.py` using `click` or simple `argparse`:
   ```bash
   python -m app.cli bootstrap --csv data/medicines.csv
   python -m app.cli bootstrap --nppa data/nppa_ceiling_prices.csv
   python -m app.cli bootstrap --pharmacies
   ```

7. **Add `scraper_runs` table** — Create Alembic migration `002_add_scraper_runs.py`:
   ```sql
   CREATE TABLE scraper_runs (
       id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
       source VARCHAR(50) NOT NULL,
       status VARCHAR(20) NOT NULL,
       items_scraped INT DEFAULT 0,
       items_ingested INT DEFAULT 0,
       items_failed INT DEFAULT 0,
       error_message TEXT,
       started_at TIMESTAMPTZ NOT NULL DEFAULT now(),
       completed_at TIMESTAMPTZ
   );
   ```

**Tests:**
- `tests/unit/test_csv_loader.py` — Test CSV cleaning functions: `test_extract_strength_from_name`, `test_normalize_dosage_form`, `test_deduplication_keeps_first`, `test_generic_detection`
- `tests/unit/test_nppa_loader.py` — Test NPPA matching: `test_exact_match_sets_dpco_flag`, `test_fuzzy_match_above_threshold`, `test_no_match_logs_warning`
- `tests/integration/test_bootstrap.py` — Load a small test CSV (50 rows) into test DB, verify row count, verify salt_composition populated, verify strength extracted correctly

**Integration:**
Builds on Step 2's database schema. Runs `alembic upgrade head` first (Step 2), then executes bootstrap scripts. The `drugs` and `pharmacies` tables are now populated and ready for search indexing (Step 4).

**Demo:**
- Run bootstrap: `docker compose exec fastapi python -m app.cli bootstrap --csv data/medicines.csv`
- `docker compose exec postgres psql -U medcompare -c "SELECT COUNT(*) FROM drugs;"` → ~253,000
- `docker compose exec postgres psql -U medcompare -c "SELECT COUNT(*) FROM drugs WHERE dpco_scheduled = true;"` → ~743
- `docker compose exec postgres psql -U medcompare -c "SELECT canonical_name, nppa_ceiling_price FROM drugs WHERE dpco_scheduled = true LIMIT 5;"` → shows drugs with ceiling prices
- `docker compose exec postgres psql -U medcompare -c "SELECT COUNT(*) FROM pharmacies;"` → 5
- `docker compose exec postgres psql -U medcompare -c "SELECT DISTINCT dosage_form FROM drugs ORDER BY dosage_form;"` → normalized dosage forms

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-3-complete.md`
- Git:
  ```bash
  git add backend/ tests/
  git commit -m "feat(data): Bootstrap drug catalog with 253K medicines and NPPA ceiling prices

  - CSV ingestion pipeline with cleaning, deduplication, strength extraction
  - NPPA ceiling price matching with fuzzy fallback
  - 5 pharmacy source records seeded
  - scraper_runs table for tracking ingestion health
  - CLI entry point for bootstrap commands

  Completes Step 3 of implementation plan"
  ```

---

### Step 4: Typesense Setup + Drug Search API

**Objective:** Create the Typesense `drugs` collection, index all 253K drugs from PostgreSQL, and expose `GET /api/v1/search` and `GET /api/v1/search/autocomplete` endpoints with typo tolerance, faceting, and Redis caching. By the end, a `curl` to the search endpoint returns ranked drug results in <200ms.

**Implementation Guidance:**

1. **Add dependencies to `requirements.txt`:**
   ```
   typesense==0.21.0
   redis[hiredis]==5.0.4
   ```

2. **`app/utils/typesense_sync.py`** — Typesense client + sync logic:
   - Initialize Typesense client using `settings.typesense_host`, `settings.typesense_port`, `settings.typesense_api_key`
   - `create_collection()`: Create `drugs` collection with schema from design Section 4.5.2:
     - Fields: `id` (string), `canonical_name` (string, sort), `brand_name` (string, optional), `salt_composition` (string), `dosage_form` (string, facet), `strength` (string, facet), `manufacturer` (string, facet), `is_generic` (bool, facet), `dpco_scheduled` (bool, facet), `lowest_price` (float, sort, optional), `pharmacy_count` (int32, sort, optional), `aliases` (string[], optional), `updated_at` (int64)
     - `default_sorting_field`: `canonical_name`
     - `token_separators`: `["-", "+", "/"]`
     - `symbols_to_index`: `["+"]`
   - `sync_all_drugs(db)`: Fetch all drugs from PostgreSQL, transform to Typesense documents, batch import with `action=upsert` in chunks of 1,000
   - `sync_drugs_by_ids(drug_ids, db)`: Selective sync for specific drug IDs (used after price ingestion)

3. **`app/utils/cache.py`** — Redis cache decorator:
   - Initialize `redis.asyncio.Redis` from `settings.redis_url`
   - `cached(prefix, ttl)` decorator: generate cache key from `prefix + hash(args)`, check Redis, return cached or call function and cache result
   - JSON serialization with `default=str` for UUID/datetime handling

4. **`app/services/search_service.py`** — Search business logic:
   - `search_drugs(query, limit=20, page=1, filters=None)`:
     - Build Typesense search params per design Section 4.5.3:
       - `query_by`: `canonical_name,brand_name,salt_composition,aliases`
       - `query_by_weights`: `4,3,2,1`
       - `num_typos`: 2
       - `drop_tokens_threshold`: 1
       - `facet_by`: `dosage_form,manufacturer,is_generic,dpco_scheduled`
       - `sort_by`: `_text_match:desc,lowest_price:asc`
     - Apply Redis cache with `prefix="search"`, `ttl=120`
   - `autocomplete_drugs(prefix)`:
     - Lighter query per design Section 4.5.4:
       - `query_by`: `canonical_name,brand_name,aliases`
       - `num_typos`: 1, `per_page`: 8
       - `include_fields`: `canonical_name,brand_name,dosage_form,strength`
     - Apply Redis cache with `prefix="autocomplete"`, `ttl=300`

5. **`app/schemas/drug.py`** — Pydantic response schemas:
   ```python
   class DrugSearchResult(BaseModel):
       id: str
       canonical_name: str
       brand_name: str | None
       salt_composition: str
       dosage_form: str
       strength: str | None
       manufacturer: str | None
       is_generic: bool
       dpco_scheduled: bool
       lowest_price: float | None
       highlight: dict | None

   class SearchResponse(BaseModel):
       results: list[DrugSearchResult]
       total: int
       page: int
       facets: dict | None

   class AutocompleteResponse(BaseModel):
       suggestions: list[dict]
   ```

6. **`app/routers/search.py`** — Search endpoints:
   ```python
   router = APIRouter(prefix="/api/v1", tags=["search"])

   @router.get("/search", response_model=SearchResponse)
   async def search_drugs(q: str = Query(..., min_length=1), limit: int = Query(20, le=50), page: int = Query(1, ge=1)):
       return await search_service.search_drugs(q, limit, page)

   @router.get("/search/autocomplete", response_model=AutocompleteResponse)
   async def autocomplete(q: str = Query(..., min_length=1)):
       return await search_service.autocomplete_drugs(q)
   ```

7. **Register router in `app/main.py`:**
   ```python
   from app.routers import search
   app.include_router(search.router)
   ```

8. **Add CLI command for indexing:**
   ```bash
   python -m app.cli index --all    # Full re-index from PostgreSQL → Typesense
   ```

9. **Add Typesense collection creation to app lifespan** — On startup, ensure collection exists (create if not).

**Tests:**
- `tests/unit/test_search_service.py` — Mock Typesense client: `test_search_builds_correct_params`, `test_autocomplete_limits_to_8`, `test_search_applies_facet_filters`, `test_empty_results_returns_empty_list`
- `tests/unit/test_cache.py` — Mock Redis: `test_cache_hit_returns_cached_value`, `test_cache_miss_calls_function`, `test_cache_key_generation`
- `tests/integration/test_search_api.py` — With test Typesense instance: `test_search_returns_200`, `test_search_empty_query_returns_422`, `test_autocomplete_returns_suggestions`, `test_search_pagination_works`, `test_search_typo_tolerance` (search "paracetamol" with typo "parcetamol")

**Integration:**
Builds on Step 3's populated `drugs` table. After running `python -m app.cli index --all`, all 253K drugs are searchable via Typesense. The search router is registered in the FastAPI app from Step 1.

**Demo:**
- Run indexing: `docker compose exec fastapi python -m app.cli index --all` → "Indexed 253,000 drugs"
- `curl "https://api.medcompare.in/api/v1/search?q=paracetamol"` → returns ranked results with highlights
- `curl "https://api.medcompare.in/api/v1/search?q=parcetamol"` → typo tolerance returns paracetamol results
- `curl "https://api.medcompare.in/api/v1/search/autocomplete?q=amox"` → returns "Amoxicillin 250mg", "Amoxicillin 500mg", etc.
- Response time < 200ms (check via `curl -w "%{time_total}"`)
- Second identical request served from Redis cache (verify via Redis `MONITOR`)

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-4-complete.md`
- Git:
  ```bash
  git add backend/ tests/
  git commit -m "feat(search): Add Typesense drug search with typo tolerance and Redis caching

  - Typesense drugs collection with 253K indexed documents
  - GET /api/v1/search with faceting, pagination, weighted field search
  - GET /api/v1/search/autocomplete with prefix matching
  - Redis cache decorator with configurable TTL
  - Typo tolerance (Levenshtein distance ≤ 2)

  Completes Step 4 of implementation plan"
  ```

---

### Step 5: Next.js Frontend Scaffold + Search UI

**Objective:** Create the Next.js 14 frontend with App Router, deploy to Vercel, configure Cloudflare DNS, and build a working search page that hits the live FastAPI search API. By the end, users can visit `medcompare.in`, type a drug name, see autocomplete suggestions, and view search results with drug cards.

**Implementation Guidance:**

1. **Initialize Next.js project:**
   ```bash
   npx create-next-app@14 frontend --typescript --tailwind --eslint --app --src-dir
   cd frontend
   npm install @tanstack/react-query axios
   npx shadcn-ui@latest init  # Select default theme, CSS variables
   npx shadcn-ui@latest add button input card badge
   ```

2. **Create frontend directory structure:**
   ```
   frontend/src/
   ├── app/
   │   ├── layout.tsx          # Root layout: QueryProvider, Navbar, Footer
   │   ├── page.tsx            # Home: hero section + search bar
   │   └── search/
   │       └── page.tsx        # Search results (SSR)
   ├── components/
   │   ├── ui/                 # shadcn/ui components (auto-generated)
   │   ├── Navbar.tsx          # Top nav with logo + search + auth placeholder
   │   ├── Footer.tsx          # Footer with links
   │   ├── SearchBar.tsx       # Autocomplete search with debounce (300ms)
   │   └── DrugCard.tsx        # Drug summary card
   ├── hooks/
   │   └── useSearch.ts        # Debounced search + autocomplete hook
   ├── lib/
   │   └── api.ts              # Axios instance with base URL
   ├── providers/
   │   └── QueryProvider.tsx   # TanStack Query provider (client component)
   └── types/
       └── drug.ts             # DrugSearchResult, SearchResponse types
   ```

3. **`lib/api.ts`** — Axios instance:
   ```typescript
   import axios from "axios";
   export const api = axios.create({
     baseURL: process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000",
   });
   ```

4. **`types/drug.ts`** — TypeScript types matching backend schemas:
   ```typescript
   export interface DrugSearchResult {
     id: string;
     canonical_name: string;
     brand_name: string | null;
     salt_composition: string;
     dosage_form: string;
     strength: string | null;
     manufacturer: string | null;
     is_generic: boolean;
     dpco_scheduled: boolean;
     lowest_price: number | null;
     highlight: Record<string, string> | null;
   }
   export interface SearchResponse {
     results: DrugSearchResult[];
     total: number;
     page: number;
   }
   ```

5. **`hooks/useSearch.ts`** — Debounced autocomplete:
   - Accept `query` string, debounce 300ms using `useEffect` + `setTimeout`
   - Call `GET /api/v1/search/autocomplete?q={query}` when debounced value changes
   - Return `{ suggestions, isLoading }`
   - Use TanStack Query's `useQuery` with `enabled: query.length >= 2`

6. **`components/SearchBar.tsx`** — Client component:
   - Text input with `onChange` feeding `useSearch` hook
   - Dropdown listbox showing autocomplete suggestions
   - On suggestion click or Enter: navigate to `/search?q={query}` using `router.push`
   - Accessible: `role="combobox"`, `aria-expanded`, `aria-activedescendant` for keyboard navigation
   - Responsive: full-width on mobile, centered with max-width on desktop

7. **`components/DrugCard.tsx`** — Drug result card:
   - Display: `canonical_name` (bold), `salt_composition` (muted), `dosage_form` + `strength` badge, `manufacturer`
   - If `dpco_scheduled`: show orange "DPCO" badge
   - If `lowest_price`: show "From ₹{price}" in green
   - If `is_generic`: show "Generic" badge
   - Link to `/drug/{id}` (placeholder for now — page built in Step 8)

8. **`app/page.tsx`** — Home page:
   - Hero section: "Compare Medicine Prices Across India" heading, subtext about 253K+ medicines
   - Centered `SearchBar` component
   - Below: "Popular Searches" section with hardcoded common drug names as clickable chips

9. **`app/search/page.tsx`** — Search results page (SSR):
   - Read `searchParams.q` and `searchParams.page` from URL
   - Server-side fetch: call `GET /api/v1/search?q={q}&page={page}&limit=20` from the server component
   - Render list of `DrugCard` components
   - Pagination controls at bottom (Previous / Next)
   - Show total results count: "Showing {start}-{end} of {total} results"
   - If no results: "No medicines found for '{q}'. Try a different search term."

10. **`app/layout.tsx`** — Root layout:
    - Wrap children in `QueryProvider`
    - Include `Navbar` (logo + search bar + "Login" placeholder button)
    - Include `Footer` (About, Privacy, Contact links)
    - Set metadata: title "MedCompare — Compare Medicine Prices in India", description for SEO

11. **Vercel deployment:**
    ```bash
    cd frontend
    vercel  # Follow prompts, link to project
    ```
    - Set env var in Vercel dashboard: `NEXT_PUBLIC_API_URL=https://api.medcompare.in`

12. **Cloudflare DNS configuration:**
    - `A` record: `api` → Oracle VM public IP (proxied)
    - `CNAME` record: `@` → `cname.vercel-dns.com` (proxied)
    - `CNAME` record: `www` → `cname.vercel-dns.com` (proxied)
    - SSL/TLS: Full (strict) mode
    - Generate Cloudflare Origin Certificate for `api.medcompare.in`, install in `nginx/certs/`

13. **Tailwind + dark mode:**
    - Configure `tailwind.config.ts` with `darkMode: "class"`
    - Mobile-first responsive breakpoints: `sm` (640px), `md` (768px), `lg` (1024px)

**Tests:**
- `tests/unit/SearchBar.test.tsx` — Using React Testing Library: `test_renders_input`, `test_shows_suggestions_on_type`, `test_navigates_on_enter`, `test_debounces_input` (mock timer)
- `tests/unit/DrugCard.test.tsx` — `test_renders_drug_name`, `test_shows_dpco_badge_when_scheduled`, `test_shows_generic_badge`, `test_shows_lowest_price`
- Manual: Visit `https://medcompare.in`, type "paracetamol", see autocomplete, press Enter, see search results page with drug cards

**Integration:**
Builds on Step 4's search API. The frontend calls `GET /api/v1/search` and `GET /api/v1/search/autocomplete` on the live backend. Cloudflare proxies `api.medcompare.in` to the Oracle VM. Vercel serves the Next.js app.

**Demo:**
- Visit `https://medcompare.in` — home page loads with hero and search bar
- Type "amoxicillin" — autocomplete dropdown shows suggestions within 300ms
- Click a suggestion or press Enter — navigates to `/search?q=amoxicillin`
- Search results page shows drug cards with name, salt, dosage form, manufacturer
- DPCO-scheduled drugs show orange badge
- Pagination works: click "Next" to see page 2
- Mobile responsive: search bar and cards stack vertically on small screens
- `curl -I https://medcompare.in` — returns 200 from Vercel
- `curl -I https://api.medcompare.in/health` — returns 200 through Cloudflare

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-5-complete.md`
- Git:
  ```bash
  git add frontend/ tests/
  git commit -m "feat(frontend): Add Next.js search UI with autocomplete and Vercel deployment

  - Next.js 14 App Router with Tailwind CSS and shadcn/ui
  - SearchBar with 300ms debounced autocomplete
  - DrugCard component with DPCO badge and price display
  - SSR search results page with pagination
  - Deployed to Vercel with Cloudflare DNS
  - TanStack Query for server state management

  Completes Step 5 of implementation plan"
  ```

---

### Step 6: Drug Name Normalization Engine

**Objective:** Implement the 6-step drug name normalization pipeline (clean → exact → fuzzy → RxNorm → salt → manual queue) with confidence scoring. Create the `drug_aliases` population logic. By the end, the normalizer can take any raw drug name string and return a matched `drug_id` with a confidence score.

**Implementation Guidance:**

1. **Add dependencies to `requirements.txt`:**
   ```
   httpx==0.27.0
   ```
   (`rapidfuzz` already added in Step 3)

2. **`app/services/normalizer_service.py`** — The core 6-step pipeline:

   - **`clean_drug_name(raw_name: str) -> str`**: Step 1 — uppercase, strip dosage form suffixes (TABLET, TAB, CAPSULE, CAP, SYRUP, SYR, INJECTION, INJ, CREAM, OINTMENT, DROP, DROPS), standardize strength notation (`(\d+)\s*(MG|ML|MCG|GM|G|IU)` → no space), remove special characters except alphanumeric/spaces/dots, collapse whitespace

   - **`NormalizerService` class** with `__init__(self, db: AsyncSession)`:
     - `_drug_names_cache`: `dict[str, UUID]` mapping cleaned canonical names + brand names → drug IDs, loaded on first use, refreshed hourly
     - `_load_drug_names()`: Query all `drugs.canonical_name`, `drugs.brand_name`, and `drug_aliases.alias_name` into the cache

   - **`async normalize(self, raw_name: str, salt: str | None = None, source: str = "unknown") -> NormalizationResult`**:
     - Returns `NormalizationResult(drug_id: UUID, confidence: float, method: str)`
     - Step 2 — Exact match: look up `clean_drug_name(raw_name)` in `_drug_names_cache`. If found → `confidence=1.0, method="exact"`
     - Step 3 — Fuzzy match: `rapidfuzz.process.extractOne(cleaned, list(_drug_names_cache.keys()), scorer=fuzz.token_sort_ratio, score_cutoff=85)`. If found → `confidence=score/100, method="fuzzy"`
     - Step 4 — RxNorm API: `GET https://rxnav.nlm.nih.gov/REST/rxcui.json?name={cleaned}`. If CUI returned, query `drugs.rxnorm_cui`. If match → `confidence=0.8, method="rxnorm"`. Cache RxNorm responses in Redis with 7-day TTL.
     - Step 5 — Salt composition match: if `salt` parameter provided, query `drugs` where `salt_composition = salt`. Pick closest strength match using string similarity. If match → `confidence=0.7, method="salt"`
     - Step 6 — Manual queue: insert new `Drug` record with `needs_review=True`, return `confidence=0.0, method="manual"`

   - **On successful match (Steps 2-5)**: insert into `drug_aliases` table `(drug_id, alias_name=raw_name, source=source)` using `ON CONFLICT DO NOTHING` to build the alias dictionary over time

3. **`app/repositories/drug_repo.py`** — Drug repository:
   ```python
   class DrugRepository:
       def __init__(self, session: AsyncSession):
           self.session = session

       async def get_by_id(self, drug_id: UUID) -> Drug | None: ...
       async def get_by_canonical_name(self, name: str) -> Drug | None: ...
       async def get_by_salt_composition(self, salt: str) -> list[Drug]: ...
       async def get_all_names_for_cache(self) -> list[tuple[str, UUID]]: ...
       async def create_drug(self, **kwargs) -> Drug: ...
       async def add_alias(self, drug_id: UUID, alias_name: str, source: str) -> None: ...
   ```

4. **`NormalizationResult` dataclass:**
   ```python
   @dataclass
   class NormalizationResult:
       drug_id: UUID
       confidence: float
       method: str  # "exact", "fuzzy", "rxnorm", "salt", "manual"
   ```

5. **Batch normalization** — `async normalize_batch(self, items: list[RawDrugItem]) -> list[NormalizationResult]`:
   - Process in batches of 1,000
   - Pre-load drug names cache before batch
   - Skip re-normalization: check if `(raw_name, source)` already exists in `drug_aliases` with confidence ≥ 0.85
   - Log stats: `Normalized {n} items: {exact}% exact, {fuzzy}% fuzzy, {rxnorm}% rxnorm, {salt}% salt, {manual}% manual`

**Tests:**
- `tests/unit/test_normalizer.py`:
  - `test_clean_removes_tablet_suffix` — "Paracetamol 500mg Tablet" → "PARACETAMOL 500MG"
  - `test_clean_standardizes_strength` — "Amoxicillin 250 mg" → "AMOXICILLIN 250MG"
  - `test_clean_removes_special_chars` — "Crocin® Advance" → "CROCIN ADVANCE"
  - `test_exact_match_returns_confidence_1` — mock DB with known drug, verify confidence=1.0
  - `test_fuzzy_match_above_threshold` — "PARACETAMOL 500 MG TAB" matches "PARACETAMOL 500MG" with confidence ≥ 0.85
  - `test_fuzzy_match_below_threshold_falls_through` — "XYZABC" doesn't match, proceeds to Step 4
  - `test_rxnorm_lookup_caches_in_redis` — mock httpx, verify Redis set called with 7-day TTL
  - `test_salt_match_picks_closest_strength` — given salt "Paracetamol" with drugs at 250mg and 500mg, raw name containing "500" picks 500mg
  - `test_no_match_creates_new_drug_with_review_flag` — verify `needs_review=True` on new drug
  - `test_alias_created_on_successful_match` — verify `drug_aliases` insert called
  - `test_batch_skips_already_normalized` — verify skip when alias already exists

- `tests/integration/test_normalizer.py`:
  - Seed test DB with 100 drugs
  - `test_normalize_known_brand_name` — "Crocin 500mg" → matches Paracetamol 500mg
  - `test_normalize_with_typo` — "Parcetamol 500mg" → fuzzy matches Paracetamol 500mg
  - `test_normalize_unknown_drug` — completely unknown name → creates new drug with needs_review

**Integration:**
Builds on Step 3's drug catalog. The normalizer queries the `drugs` and `drug_aliases` tables populated in Step 3. It will be consumed by the scraping pipeline in Step 7 to map scraped drug names to canonical drug records.

**Demo:**
- Run normalizer interactively via CLI:
  ```bash
  docker compose exec fastapi python -m app.cli normalize "Crocin Advance 500mg Tablet"
  # Output: drug_id=abc123, confidence=0.92, method=fuzzy
  ```
- Run batch normalization on a test file of 100 raw drug names:
  ```bash
  docker compose exec fastapi python -m app.cli normalize --batch test_names.txt
  # Output: 100 items: 45% exact, 35% fuzzy, 10% rxnorm, 5% salt, 5% manual
  ```
- Verify aliases created: `SELECT COUNT(*) FROM drug_aliases;` shows new entries

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-6-complete.md`
- Git:
  ```bash
  git add backend/ tests/
  git commit -m "feat(normalizer): Add 6-step drug name normalization pipeline with confidence scoring

  - Clean/standardize → exact → fuzzy (RapidFuzz) → RxNorm → salt → manual queue
  - Confidence scoring: 1.0 (exact) to 0.0 (unmatched)
  - Auto-populates drug_aliases on successful matches
  - Batch processing with skip-if-already-normalized optimization
  - RxNorm API responses cached in Redis (7-day TTL)

  Completes Step 6 of implementation plan"
  ```

---

### Step 7: Scraping Pipeline — GitHub Actions Cron, Scrapy Spiders, Price Ingestion

**Objective:** Build Scrapy spiders for NPPA and Jan Aushadhi (free government sources), the R2 upload pipeline, GitHub Actions cron scheduling, and the backend ingestion service that normalizes + upserts prices into PostgreSQL and syncs to Typesense. By the end, a scheduled GitHub Action scrapes prices and they appear in the database.

**Implementation Guidance:**

1. **Add scraper dependencies** — `backend/scrapers/requirements.txt`:
   ```
   scrapy==2.11.1
   scrapy-playwright==0.0.40
   boto3==1.34.0
   beautifulsoup4==4.12.3
   ```

2. **Create Scrapy project structure:**
   ```
   backend/scrapers/
   ├── scrapy.cfg
   ├── requirements.txt
   ├── medcompare_scrapers/
   │   ├── __init__.py
   │   ├── settings.py          # BOT_NAME, DOWNLOAD_DELAY=2, ROBOTSTXT_OBEY=True, pipelines
   │   ├── items.py             # ScrapedDrugItem dataclass
   │   ├── pipelines.py         # ValidationPipeline, DeduplicationPipeline, JsonExportPipeline, R2UploadPipeline
   │   ├── middlewares.py       # User-Agent rotation middleware
   │   └── spiders/
   │       ├── __init__.py
   │       ├── nppa_spider.py   # Monthly NPPA ceiling price scraper
   │       └── janaushadhi_spider.py  # Weekly Jan Aushadhi price scraper
   └── bootstrap/               # (from Step 3)
   ```

3. **`medcompare_scrapers/settings.py`:**
   - `CONCURRENT_REQUESTS = 8`, `DOWNLOAD_DELAY = 2`, `AUTOTHROTTLE_ENABLED = True`
   - `ITEM_PIPELINES`: ValidationPipeline (100) → DeduplicationPipeline (200) → JsonExportPipeline (300) → R2UploadPipeline (400)
   - R2 credentials from Scrapy settings (passed via `-s` flag)

4. **`medcompare_scrapers/items.py`:**
   ```python
   @dataclass
   class ScrapedDrugItem:
       name: str
       salt_composition: str | None = None
       price: float | None = None
       mrp: float | None = None
       manufacturer: str | None = None
       in_stock: bool = True
       source_url: str | None = None
       source: str = ""  # "nppa", "janaushadhi", "onemg", "netmeds"
   ```

5. **`spiders/nppa_spider.py`** — NPPA ceiling price spider:
   - Target: `nppaindia.nic.in` ceiling price list page
   - Method: HTTP GET + BeautifulSoup HTML table parsing (no JS rendering needed)
   - Extract: drug_name, ceiling_price, dosage_form, strength, pack_size
   - Schedule: Monthly (1st of month)

6. **`spiders/janaushadhi_spider.py`** — Jan Aushadhi spider:
   - Target: `janaushadhi.gov.in` product catalog
   - Method: Reverse-engineer XHR API endpoints (inspect network tab for JSON endpoints)
   - Extract: product_name, mrp, composition, category
   - Schedule: Weekly (Sunday)

7. **`medcompare_scrapers/pipelines.py`:**
   - `ValidationPipeline`: Drop items missing `name` or `price`, log dropped items
   - `DeduplicationPipeline`: Track seen `(name, source)` pairs, drop duplicates within a run
   - `JsonExportPipeline`: Write validated items to `{source}_{date}.json` locally
   - `R2UploadPipeline`: Upload JSON to Cloudflare R2 at `s3://{bucket}/{source}/{YYYY-MM-DD}/{source}_prices.json` using `boto3` with S3-compatible endpoint

8. **`app/services/ingestion_service.py`** — Backend ingestion:
   - `async ingest_from_r2(source: str, date: str, db: AsyncSession)`:
     1. Download JSON from R2 using `boto3`
     2. Create `scraper_runs` record with `status="running"`
     3. For each item, call `normalizer_service.normalize(item.name, salt=item.salt_composition, source=source)`
     4. Upsert into `drug_prices` (ON CONFLICT `drug_id, pharmacy_id` DO UPDATE price, mrp, scraped_at)
     5. Insert into `price_history` (append-only)
     6. Collect changed `drug_id`s
     7. Call `typesense_sync.sync_drugs_by_ids(changed_drug_ids)` to update search index with new lowest prices
     8. Update `scraper_runs` with `status="completed"`, `items_ingested`, `items_failed`
   - Process in batches of 1,000 with transaction per batch

9. **`app/routers/admin.py`** — Admin ingestion trigger endpoint:
   ```python
   @router.post("/api/v1/admin/scrapers/{source}/trigger")
   async def trigger_ingestion(source: str, request: Request, db: AsyncSession = Depends(get_db)):
       token = request.headers.get("Authorization", "").replace("Bearer ", "")
       if token != settings.admin_api_token:
           raise HTTPException(403, "Invalid admin token")
       result = await ingestion_service.ingest_from_r2(source, date.today().isoformat(), db)
       return {"status": "ok", "items_ingested": result.items_ingested}
   ```

10. **`.github/workflows/scrape.yml`** — GitHub Actions workflow:
    ```yaml
    name: Price Scraping Pipeline
    on:
      schedule:
        - cron: '0 18 1 * *'     # Monthly 1st (NPPA)
        - cron: '30 21 * * 0'    # Weekly Sunday (Jan Aushadhi)
      workflow_dispatch:
        inputs:
          spider:
            description: 'Spider to run'
            required: true
            type: choice
            options: [nppa, janaushadhi]
    jobs:
      scrape:
        runs-on: ubuntu-latest
        steps:
          - uses: actions/checkout@v4
          - uses: actions/setup-python@v5
            with: { python-version: '3.12' }
          - run: pip install -r backend/scrapers/requirements.txt
          - run: |
              cd backend/scrapers
              scrapy crawl ${{ github.event.inputs.spider || 'nppa' }}_spider \
                -s R2_BUCKET=${{ secrets.R2_BUCKET }} \
                -s R2_ACCESS_KEY=${{ secrets.R2_ACCESS_KEY }} \
                -s R2_SECRET_KEY=${{ secrets.R2_SECRET_KEY }} \
                -s R2_ENDPOINT=${{ secrets.R2_ENDPOINT }}
          - name: Trigger ingestion
            run: |
              curl -X POST "https://api.medcompare.in/api/v1/admin/scrapers/${{ github.event.inputs.spider || 'nppa' }}/trigger" \
                -H "Authorization: Bearer ${{ secrets.ADMIN_API_TOKEN }}"
    ```

**Tests:**
- `tests/unit/test_pipelines.py` — `test_validation_drops_missing_price`, `test_validation_drops_missing_name`, `test_dedup_removes_duplicate_name_source`, `test_json_export_writes_file`
- `tests/unit/test_ingestion_service.py` — Mock R2 + DB: `test_ingest_upserts_drug_prices`, `test_ingest_appends_price_history`, `test_ingest_triggers_typesense_sync`, `test_ingest_creates_scraper_run_record`, `test_ingest_handles_normalization_failure_gracefully`
- `tests/integration/test_ingestion.py` — With test DB: seed 10 drugs, create a mock JSON file with 5 matching items, run ingestion, verify `drug_prices` has 5 rows, verify `price_history` has 5 rows, verify Typesense documents updated

**Integration:**
Builds on Step 6's normalizer and Step 4's Typesense sync. The ingestion service calls the normalizer for each scraped item, upserts prices into the DB (Step 2 schema), and syncs updated drugs to Typesense (Step 4). The admin trigger endpoint is registered in the FastAPI app.

**Demo:**
- Manually trigger GitHub Action via `workflow_dispatch` with spider=`janaushadhi`
- Action runs, scrapes Jan Aushadhi, uploads JSON to R2, triggers ingestion
- `docker compose exec postgres psql -U medcompare -c "SELECT COUNT(*) FROM drug_prices;"` → shows new price records
- `docker compose exec postgres psql -U medcompare -c "SELECT COUNT(*) FROM price_history;"` → shows history entries
- `docker compose exec postgres psql -U medcompare -c "SELECT source, status, items_ingested FROM scraper_runs ORDER BY started_at DESC LIMIT 1;"` → shows completed run
- Search for a Jan Aushadhi drug on the frontend → `lowest_price` now populated on drug cards

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-7-complete.md`
- Git:
  ```bash
  git add backend/ .github/ tests/
  git commit -m "feat(scraping): Add Scrapy spiders for NPPA + Jan Aushadhi with R2 pipeline

  - NPPA ceiling price spider (monthly)
  - Jan Aushadhi product catalog spider (weekly)
  - Validation, deduplication, JSON export, R2 upload pipelines
  - Backend ingestion service: R2 → normalize → upsert → Typesense sync
  - GitHub Actions cron workflow with manual trigger
  - Admin API endpoint for ingestion triggering

  Completes Step 7 of implementation plan"
  ```

---

### Step 8: Price Comparison API + UI

**Objective:** Build the drug detail API endpoints (`GET /drugs/{id}/prices`, `GET /drugs/{id}/alternatives`, `GET /drugs/{id}/history`) and the frontend drug detail page with price comparison table, generic alternatives list, NPPA ceiling price display, and price history chart placeholder. By the end, users can click a drug from search results and see prices from all pharmacies.

**Implementation Guidance:**

1. **`app/services/drug_service.py`** — Drug business logic:
   - `async get_drug(drug_id: UUID, db) -> Drug`: Fetch drug by ID, raise 404 if not found
   - `async get_drug_prices(drug_id: UUID, user: User | None, db) -> list[PriceEntry]`:
     - Query `drug_prices` JOIN `pharmacies` WHERE `drug_id`, ORDER BY `price ASC`
     - Free tier (user is None or tier="free"): return first 3 results only
     - Plus/Family tier: return all results
     - Each entry includes: pharmacy name, pharmacy logo, price, mrp, discount_pct, in_stock, source_url, scraped_at
   - `async get_alternatives(drug_id: UUID, db) -> AlternativesResponse`:
     - Get the drug's `salt_composition`
     - Query all drugs with same `salt_composition`, exclude the queried drug
     - For each alternative, include lowest price from `drug_prices`
     - Calculate `savings_pct = (queried_drug_price - alt_price) / queried_drug_price * 100`
     - Sort by price ascending
     - Flag Jan Aushadhi generics with `is_jan_aushadhi: true`
   - `async get_price_history(drug_id: UUID, days: int, db) -> list[PriceHistoryLine]`:
     - Query `price_history_daily` continuous aggregate for the drug
     - Group by pharmacy, return `{pharmacy_name, points: [{date, avg_price}]}`
     - Default 30 days, max 90 days

2. **`app/schemas/drug.py`** — Add response schemas:
   ```python
   class PriceEntry(BaseModel):
       pharmacy_name: str
       pharmacy_logo: str | None
       price: float
       mrp: float | None
       discount_pct: float | None
       in_stock: bool
       source_url: str | None
       scraped_at: datetime

   class DrugDetail(BaseModel):
       id: str
       canonical_name: str
       brand_name: str | None
       salt_composition: str
       dosage_form: str
       strength: str | None
       manufacturer: str | None
       is_generic: bool
       dpco_scheduled: bool
       nppa_ceiling_price: float | None

   class AlternativeDrug(BaseModel):
       id: str
       canonical_name: str
       manufacturer: str | None
       lowest_price: float | None
       savings_pct: float | None
       is_jan_aushadhi: bool

   class PriceHistoryPoint(BaseModel):
       date: str
       avg_price: float

   class PriceHistoryLine(BaseModel):
       pharmacy_name: str
       points: list[PriceHistoryPoint]
   ```

3. **`app/routers/drugs.py`** — Drug endpoints:
   ```python
   router = APIRouter(prefix="/api/v1", tags=["drugs"])

   @router.get("/drugs/{drug_id}", response_model=DrugDetail)
   async def get_drug(drug_id: UUID, db = Depends(get_db)): ...

   @router.get("/drugs/{drug_id}/prices")
   async def get_prices(drug_id: UUID, db = Depends(get_db)):
       # No auth required — free tier gets 3, logged-in gets based on tier
       ...

   @router.get("/drugs/{drug_id}/alternatives")
   async def get_alternatives(drug_id: UUID, db = Depends(get_db)): ...

   @router.get("/drugs/{drug_id}/history")
   async def get_history(drug_id: UUID, days: int = Query(30, le=90), db = Depends(get_db)):
       # Requires Plus+ tier — enforced in Step 11, for now return data for all
       ...
   ```

4. **Frontend — Drug detail page** `frontend/src/app/drug/[id]/page.tsx` (SSR):
   - Server-side fetch: `GET /api/v1/drugs/{id}`, `GET /api/v1/drugs/{id}/prices`, `GET /api/v1/drugs/{id}/alternatives`
   - Layout: Drug header (name, salt, manufacturer, dosage form, strength) → Price table → Alternatives list
   - If `dpco_scheduled`: show `NPPABadge` component with ceiling price

5. **`components/PriceTable.tsx`** — Price comparison table:
   - Columns: Pharmacy (logo + name), Price (₹), MRP, Discount %, Stock, Buy button
   - Sorted by price ascending (already sorted from API)
   - If free tier and >3 results: show 3 rows + blurred rows with "Upgrade to Plus to see all prices" CTA
   - NPPA ceiling price shown as a highlighted reference row if `dpco_scheduled`
   - "Buy" button links to pharmacy URL (affiliate tracking added in Step 15)
   - `data-testid="price-row"` and `data-testid="price-value"` for E2E testing

6. **`components/AlternativesList.tsx`** — Generic alternatives:
   - Card list showing: drug name, manufacturer, lowest price, savings % badge
   - Jan Aushadhi drugs get a green "Jan Aushadhi" badge
   - Each card links to `/drug/{alt_id}`
   - "Save ₹X (Y%)" shown in green for cheaper alternatives

7. **`components/NPPABadge.tsx`** — DPCO indicator:
   - Orange badge: "DPCO Scheduled"
   - Below badge: "NPPA Ceiling Price: ₹{ceiling_price}"
   - Tooltip explaining what DPCO means

8. **`components/PriceChart.tsx`** — Price history chart (placeholder):
   - Install `recharts`: `npm install recharts`
   - Line chart component that accepts `PriceHistoryLine[]` data
   - One line per pharmacy, color-coded
   - NPPA ceiling price as horizontal dashed reference line
   - Date range selector (7d / 30d / 90d)
   - For now, render with sample data; wired to real API in Step 11 when auth is available

9. **Add `frontend/src/app/drug/[id]/history/page.tsx`** — Price history page:
   - Client component (requires auth — placeholder "Login to view price history" for now)
   - Renders `PriceChart` component

**Tests:**
- `tests/unit/test_drug_service.py` — `test_get_prices_free_tier_returns_3`, `test_get_prices_plus_returns_all`, `test_alternatives_sorted_by_price`, `test_alternatives_calculates_savings_pct`, `test_history_respects_day_limit`
- `tests/integration/test_drugs_api.py` — Seed drug with 5 pharmacy prices: `test_get_drug_returns_detail`, `test_get_prices_returns_sorted`, `test_get_alternatives_by_salt`, `test_drug_not_found_returns_404`
- `tests/unit/PriceTable.test.tsx` — `test_renders_price_rows`, `test_shows_nppa_ceiling_line`, `test_shows_upgrade_cta_for_free_tier`
- `tests/unit/AlternativesList.test.tsx` — `test_renders_alternatives`, `test_shows_jan_aushadhi_badge`, `test_shows_savings_percentage`

**Integration:**
Builds on Step 7's price data in `drug_prices` and Step 5's frontend. Drug cards from search results (Step 5) now link to `/drug/{id}` which renders the full detail page. Price data from Step 7's ingestion is displayed in the price table.

**Demo:**
- Search for "Paracetamol" on the frontend → click a result → drug detail page loads
- Price table shows prices from Jan Aushadhi and any other scraped sources, sorted cheapest first
- DPCO-scheduled drugs show orange NPPA badge with ceiling price
- "Generic Alternatives" section shows other drugs with same salt composition
- Savings percentage displayed: "Save 60% vs branded"
- Jan Aushadhi alternatives have green badge
- Price history page shows placeholder chart (or "Login required" message)

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-8-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(prices): Add price comparison API and drug detail UI

  - GET /drugs/{id}/prices with tier-based result limiting
  - GET /drugs/{id}/alternatives with savings calculation
  - GET /drugs/{id}/history from TimescaleDB continuous aggregate
  - Drug detail page with PriceTable, AlternativesList, NPPABadge
  - PriceChart component with Recharts (placeholder data)
  - Free tier shows 3 prices with upgrade CTA

  Completes Step 8 of implementation plan"
  ```

---

### Step 9: Pharmacy Locator — Google Maps Places API + Map UI

**Objective:** Integrate Google Maps Places API to find nearby pharmacies, expose `GET /api/v1/pharmacies/nearby`, and build the pharmacy locator page with an interactive map. By the end, users can see nearby pharmacies on a map filtered by type.

**Implementation Guidance:**

1. **`app/services/pharmacy_service.py`** — Google Maps integration:
   - `async find_nearby_pharmacies(lat: float, lng: float, radius: int = 5000, pharmacy_type: str | None = None) -> list[PharmacyResult]`:
     - Call Google Maps Places API (Nearby Search): `https://maps.googleapis.com/maps/api/place/nearbysearch/json?location={lat},{lng}&radius={radius}&type=pharmacy&key={api_key}`
     - Map results to `PharmacyResult` objects: name, address, lat, lng, rating, open_now, place_id
     - If `pharmacy_type` filter provided ("online", "offline", "government"), filter results accordingly
     - Cache results in Redis with key `pharmacies:{lat:.2f}:{lng:.2f}:{radius}`, TTL=3600 (1 hour)
   - Use `httpx.AsyncClient` for the API call

2. **`app/schemas/pharmacy.py`:**
   ```python
   class PharmacyResult(BaseModel):
       name: str
       address: str
       lat: float
       lng: float
       rating: float | None
       open_now: bool | None
       place_id: str
       type: str  # "offline" for Google Maps results

   class NearbyResponse(BaseModel):
       pharmacies: list[PharmacyResult]
   ```

3. **`app/routers/pharmacies.py`:**
   ```python
   @router.get("/api/v1/pharmacies/nearby", response_model=NearbyResponse)
   async def nearby_pharmacies(
       lat: float = Query(...), lng: float = Query(...),
       radius: int = Query(5000, le=25000),
       type: str | None = Query(None),
   ):
       return await pharmacy_service.find_nearby_pharmacies(lat, lng, radius, type)
   ```

4. **Frontend — Pharmacy locator page** `frontend/src/app/pharmacies/page.tsx`:
   - Client component (needs browser geolocation API)
   - On mount: request geolocation permission via `navigator.geolocation.getCurrentPosition()`
   - On location received: call `GET /api/v1/pharmacies/nearby?lat={lat}&lng={lng}`
   - Display results in split view: map on left/top, list on right/bottom

5. **`components/PharmacyMap.tsx`** — Google Maps embed:
   - Use `@react-google-maps/api` package: `npm install @react-google-maps/api`
   - Render Google Map centered on user location
   - Markers for each pharmacy result
   - Info window on marker click: pharmacy name, address, rating, open/closed status
   - User location shown as blue dot

6. **Filter controls:**
   - Radius slider: 1km to 25km (default 5km)
   - Type filter buttons: All, Offline, Government (Jan Aushadhi)
   - Filters trigger new API call with updated params

7. **Pharmacy list** alongside map:
   - Cards showing: pharmacy name, address, distance (calculated client-side), rating stars, open/closed badge
   - Click card → center map on that pharmacy

**Tests:**
- `tests/unit/test_pharmacy_service.py` — Mock httpx: `test_calls_google_maps_with_correct_params`, `test_caches_results_in_redis`, `test_returns_empty_for_no_results`, `test_filters_by_type`
- `tests/integration/test_pharmacies_api.py` — Mock Google Maps API response: `test_nearby_returns_pharmacies`, `test_radius_parameter_respected`, `test_missing_lat_lng_returns_422`
- `tests/unit/PharmacyMap.test.tsx` — `test_renders_map_container`, `test_shows_pharmacy_markers`

**Integration:**
Builds on Step 5's frontend scaffold. The pharmacy locator is a new page accessible from the Navbar. It uses the same API client (`lib/api.ts`) and TanStack Query pattern established in Step 5.

**Demo:**
- Navigate to `https://medcompare.in/pharmacies`
- Browser requests geolocation permission → allow
- Map loads centered on user's location with pharmacy markers
- Pharmacy list shows nearby pharmacies with addresses and ratings
- Adjust radius slider to 10km → more pharmacies appear
- Click "Government" filter → only Jan Aushadhi stores shown (if any nearby)
- Click a pharmacy card → map pans to that location with info window

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-9-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(pharmacies): Add pharmacy locator with Google Maps integration

  - GET /api/v1/pharmacies/nearby with Google Maps Places API
  - Redis caching for pharmacy results (1-hour TTL)
  - Interactive map with pharmacy markers and info windows
  - Radius slider (1-25km) and pharmacy type filters
  - Split view: map + pharmacy list

  Completes Step 9 of implementation plan"
  ```

---

### Step 10: Authentication — Email/Password + Google OAuth, JWT, Protected Routes

**Objective:** Implement the full authentication system: email/password registration and login, Google OAuth flow, JWT access + refresh tokens (RS256), protected route middleware, and the frontend auth UI. By the end, users can register, log in, and access protected endpoints.

**Implementation Guidance:**

1. **Add dependencies to `requirements.txt`:**
   ```
   bcrypt==4.1.3
   python-jose[cryptography]==3.3.0
   authlib==1.3.0
   ```

2. **Generate RS256 key pair:**
   ```bash
   openssl genrsa -out keys/private.pem 2048
   openssl rsa -in keys/private.pem -pubout -out keys/public.pem
   ```
   Store in `backend/keys/` (gitignored), mounted as Docker volume.

3. **`app/utils/security.py`** — Password hashing + JWT:
   - `hash_password(password: str) -> str`: bcrypt with cost factor 12
   - `verify_password(password: str, hash: str) -> bool`: bcrypt verify
   - `create_access_token(user: User) -> str`: RS256 JWT with claims `{sub: user.id, email, tier, type: "access", exp: now+15min}`
   - `decode_access_token(token: str) -> dict`: Verify RS256 signature, check expiry
   - `create_refresh_token() -> str`: Generate opaque UUID, hash with SHA-256 for DB storage
   - Load private/public keys from `settings.jwt_private_key_path` / `settings.jwt_public_key_path`

4. **`app/services/auth_service.py`:**
   - `async register(email, password, name, db) -> TokenPair`: Create user with hashed password, generate tokens, return `{access_token, refresh_token, user}`
   - `async login(email, password, db) -> TokenPair`: Verify credentials, generate tokens
   - `async google_oauth_redirect() -> str`: Build Google OAuth URL with state (stored in Redis, 5-min TTL)
   - `async google_oauth_callback(code, state, db) -> TokenPair`: Verify state, exchange code for Google tokens, fetch user info, find-or-create user, generate tokens
   - `async refresh(refresh_token, db) -> TokenPair`: Validate refresh token, rotate (invalidate old, create new), return new token pair
   - `async logout(refresh_token, db)`: Delete refresh token from DB

5. **`app/repositories/user_repo.py`:**
   ```python
   class UserRepository:
       async def get_by_id(self, user_id: UUID) -> User | None: ...
       async def get_by_email(self, email: str) -> User | None: ...
       async def create(self, email, name, auth_provider, password_hash=None) -> User: ...
   ```

6. **`app/dependencies.py`** — Auth dependencies:
   - `get_current_user(token = Depends(oauth2_scheme), db = Depends(get_db)) -> User`: Decode JWT, fetch user from DB, raise 401 if invalid/expired
   - `get_optional_user(...)  -> User | None`: Same but returns None instead of raising (for endpoints that work for both anonymous and authenticated users)
   - `require_tier(minimum_tier: str)`: Dependency factory that checks `user.subscription_tier` against tier hierarchy `{free: 0, plus: 1, family: 2}`

7. **`app/routers/auth.py`:**
   ```python
   @router.post("/api/v1/auth/register")    # {email, password, name} → {access_token, refresh_token, user}
   @router.post("/api/v1/auth/login")       # {email, password} → {access_token, refresh_token, user}
   @router.post("/api/v1/auth/refresh")     # Cookie refresh_token → {access_token, user} + new cookie
   @router.post("/api/v1/auth/logout")      # Invalidate refresh token
   @router.get("/api/v1/auth/google")       # → 302 redirect to Google consent
   @router.get("/api/v1/auth/google/callback")  # → 302 redirect to frontend with tokens
   ```
   - Refresh token set as `httpOnly`, `Secure`, `SameSite=Lax` cookie with 30-day max_age
   - Access token returned in JSON body (stored in memory on frontend)

8. **`app/routers/users.py`:**
   ```python
   @router.get("/api/v1/users/me")  # Requires auth → returns user profile
   ```

9. **Frontend auth pages:**
   - `frontend/src/app/auth/login/page.tsx` — Email + password form, "Sign in with Google" button
   - `frontend/src/app/auth/register/page.tsx` — Name + email + password form, "Sign up with Google" button
   - `frontend/src/app/auth/callback/page.tsx` — Google OAuth callback handler: extract token from URL, store in auth context, redirect to dashboard

10. **`frontend/src/providers/AuthProvider.tsx`** — React context:
    - State: `user`, `accessToken`, `isAuthenticated`, `isLoading`
    - `login(email, password)`: call API, store access token in memory, refresh token auto-set as cookie
    - `loginWithGoogle()`: redirect to `GET /api/v1/auth/google`
    - `logout()`: call API, clear state
    - `refreshToken()`: call `POST /api/v1/auth/refresh`, update access token
    - Auto-refresh: set interval to refresh token 1 minute before expiry (14 min)
    - On mount: attempt silent refresh to restore session

11. **`frontend/src/hooks/useAuth.ts`** — Convenience hook wrapping AuthProvider context

12. **`frontend/src/lib/api.ts`** — Add Axios interceptor:
    - Request interceptor: attach `Authorization: Bearer {accessToken}` header if available
    - Response interceptor: on 401, attempt token refresh, retry original request

13. **Update Navbar** — Show user name + avatar when logged in, "Login" button when not

14. **Wire `get_optional_user` into price endpoint** — Update `GET /drugs/{id}/prices` to accept optional auth and limit results based on tier

**Tests:**
- `tests/unit/test_security.py` — `test_hash_and_verify_password`, `test_create_access_token_contains_claims`, `test_decode_valid_token`, `test_decode_expired_token_raises`, `test_decode_invalid_signature_raises`
- `tests/unit/test_auth_service.py` — `test_register_creates_user`, `test_register_duplicate_email_raises`, `test_login_valid_credentials`, `test_login_wrong_password_raises`, `test_refresh_rotates_token`
- `tests/integration/test_auth_api.py` — `test_register_returns_tokens`, `test_login_returns_tokens`, `test_protected_endpoint_without_token_returns_401`, `test_protected_endpoint_with_token_returns_200`, `test_refresh_returns_new_tokens`, `test_logout_invalidates_refresh`
- `tests/unit/AuthProvider.test.tsx` — `test_login_sets_user`, `test_logout_clears_state`, `test_auto_refresh_on_mount`

**Integration:**
Builds on all previous steps. The `get_optional_user` dependency is wired into the price endpoint (Step 8) to enforce tier-based result limiting. The Navbar (Step 5) now shows auth state. Google OAuth callback redirects to the frontend callback page.

**Demo:**
- Visit `/auth/register` → fill form → submit → redirected to home page, logged in
- Navbar shows user name
- Visit `/auth/login` → log in with credentials → redirected to home
- Click "Sign in with Google" → Google consent screen → callback → logged in
- Visit a drug detail page → price table shows 3 results (free tier)
- `curl -H "Authorization: Bearer {token}" /api/v1/users/me` → returns user profile
- Close browser, reopen → session restored via refresh token (silent refresh)

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-10-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(auth): Add email/password + Google OAuth authentication with JWT

  - RS256 JWT access tokens (15-min expiry) + refresh token rotation
  - Email/password registration and login with bcrypt
  - Google OAuth flow with state verification
  - AuthProvider context with auto-refresh and Axios interceptors
  - Login, register, and callback pages
  - Tier-based access control dependency

  Completes Step 10 of implementation plan"
  ```

---

### Step 11: Subscription & Billing — Razorpay Plans, Webhook Handler, Tier Enforcement

**Objective:** Integrate Razorpay Subscriptions API for Plus (₹99/mo) and Family (₹299/mo) plans, implement the webhook handler for subscription lifecycle events, enforce tier-based access on all protected endpoints, and build the subscription management UI. By the end, users can subscribe, pay via UPI/card, and their tier upgrades automatically.

**Implementation Guidance:**

1. **Add dependency:** `razorpay==1.4.2` to `requirements.txt`

2. **`app/services/subscription_service.py`:**
   - Initialize `razorpay.Client(auth=(key_id, key_secret))`
   - `async create_subscription(user: User, plan: str, db) -> dict`:
     - Map plan name to Razorpay plan ID from settings (`RAZORPAY_PLUS_PLAN_ID`, `RAZORPAY_FAMILY_PLAN_ID`)
     - Call `client.subscription.create({plan_id, total_count: 0, customer_notify: 1})`
     - Insert `RazorpaySubscription` record with `status="created"`
     - Return `{razorpay_subscription_id, short_url}`
   - `async cancel_subscription(user: User, db)`:
     - Fetch active subscription from DB
     - Call `client.subscription.cancel(sub_id, {cancel_at_cycle_end: True})`
     - Update status to "cancelled"

3. **`app/routers/webhooks.py`** — Razorpay webhook handler:
   - `POST /api/v1/webhooks/razorpay`:
     - Read raw body + `X-Razorpay-Signature` header
     - Verify HMAC-SHA256 signature using `client.utility.verify_webhook_signature()`
     - Parse event type and subscription entity
     - Event handlers:
       - `subscription.authenticated` → update status
       - `subscription.activated` → update status to "active", set `user.subscription_tier` to plan tier, set `user.subscription_expiry = current_end`
       - `subscription.charged` → extend `user.subscription_expiry` by 30 days
       - `subscription.pending` → update status (grace period)
       - `subscription.halted` → update status, send warning email
       - `subscription.cancelled` → update status (user keeps tier until expiry)
       - `subscription.paused` / `subscription.resumed` → update status
     - Idempotent: check if event already processed (store `razorpay_payment_id` to prevent duplicates)

4. **`app/routers/subscription.py`:**
   ```python
   @router.post("/api/v1/users/me/subscription")   # {plan: "plus"|"family"} → {subscription_id, short_url}
   @router.delete("/api/v1/users/me/subscription")  # Cancel subscription
   @router.get("/api/v1/users/me/subscription")     # Get current subscription status
   ```

5. **Tier enforcement** — Wire `require_tier()` into existing endpoints:
   - `GET /drugs/{id}/history` → `require_tier("plus")`
   - `GET /users/me/alerts` → `require_tier("plus")` (prepared for Step 12)
   - `GET /users/me/family` → `require_tier("family")` (prepared for Step 14)
   - Update `GET /drugs/{id}/prices` to use `get_optional_user` and limit by tier

6. **Subscription expiry cron** — Add to `app/main.py` lifespan or use a background task:
   - Daily check: `UPDATE users SET subscription_tier = 'free' WHERE subscription_expiry < now() AND subscription_tier != 'free'`
   - Run via a simple async task on app startup that sleeps until next midnight

7. **Frontend — Pricing page** `frontend/src/app/pricing/page.tsx`:
   - Three `SubscriptionCard` components side by side: Free, Plus (₹99/mo), Family (₹299/mo)
   - Feature comparison table per design Section 2.2
   - "Subscribe" button triggers Razorpay checkout

8. **`frontend/src/hooks/useSubscription.ts`:**
   - `subscribe(plan)`: call `POST /api/v1/users/me/subscription`, load Razorpay checkout script, open checkout modal with returned `subscription_id`
   - Handle checkout success/failure callbacks

9. **`frontend/src/lib/razorpay.ts`** — Load Razorpay checkout script dynamically:
   ```typescript
   export function loadRazorpayScript(): Promise<void> {
     return new Promise((resolve) => {
       const script = document.createElement("script");
       script.src = "https://checkout.razorpay.com/v1/checkout.js";
       script.onload = () => resolve();
       document.body.appendChild(script);
     });
   }
   ```

10. **`components/SubscriptionCard.tsx`** — Plan card:
    - Plan name, price, feature list, CTA button
    - Current plan highlighted with "Current Plan" badge
    - Upgrade/downgrade logic based on current tier

11. **Frontend — Subscription management** `frontend/src/app/dashboard/subscription/page.tsx`:
    - Show current plan, next billing date, payment method
    - "Cancel Subscription" button with confirmation modal
    - "Change Plan" option

**Tests:**
- `tests/unit/test_subscription_service.py` — Mock Razorpay client: `test_create_subscription_calls_razorpay`, `test_cancel_subscription_calls_razorpay`, `test_create_subscription_saves_record`
- `tests/unit/test_webhook_handler.py` — `test_valid_signature_processes_event`, `test_invalid_signature_returns_400`, `test_activated_upgrades_tier`, `test_charged_extends_expiry`, `test_cancelled_preserves_until_expiry`, `test_duplicate_event_ignored`
- `tests/integration/test_subscription_api.py` — `test_create_subscription_returns_id`, `test_cancel_subscription`, `test_tier_enforcement_on_history_endpoint`, `test_free_user_cannot_access_plus_features`
- `tests/unit/SubscriptionCard.test.tsx` — `test_renders_plan_details`, `test_highlights_current_plan`

**Integration:**
Builds on Step 10's auth system. The `require_tier()` dependency uses the `user.subscription_tier` field set by the webhook handler. The pricing page is linked from the Navbar. Tier enforcement is applied to the price history endpoint (Step 8) and will be applied to alerts (Step 12) and family (Step 14).

**Demo:**
- Visit `/pricing` → see three plan cards with feature comparison
- Click "Subscribe to Plus" → Razorpay checkout modal opens
- Complete payment (use Razorpay test mode) → webhook fires → tier upgrades to "plus"
- Visit drug detail → price table now shows all results (not limited to 3)
- Visit `/drug/{id}/history` → price history chart loads (was previously blocked)
- Visit `/dashboard/subscription` → shows "Plus" plan, next billing date
- Click "Cancel" → subscription cancelled, access retained until expiry

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-11-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(billing): Add Razorpay subscription billing with tier enforcement

  - Razorpay Subscriptions API integration (Plus ₹99/mo, Family ₹299/mo)
  - Webhook handler for full subscription lifecycle (8 event types)
  - HMAC-SHA256 signature verification
  - Tier enforcement middleware on protected endpoints
  - Pricing page with Razorpay checkout integration
  - Subscription management UI (view, cancel)
  - Daily expiry cron for automatic tier downgrade

  Completes Step 11 of implementation plan"
  ```

---

### Step 12: Price Alerts — Alert CRUD, Evaluation Job, Email + Push Notifications

**Objective:** Build the price alert system: users create alerts with a target price, the evaluation job runs after each price ingestion and triggers notifications via email (Resend) and PWA push (pywebpush). By the end, a user sets a price alert and receives an email when the price drops.

**Implementation Guidance:**

1. **Add dependencies to `requirements.txt`:**
   ```
   resend==1.0.1
   pywebpush==2.0.0
   ```

2. **`app/services/notification_service.py`:**
   - `async send_email(to: str, subject: str, html: str)`: Call Resend API with `from="MedCompare <alerts@medcompare.in>"`
   - `async send_price_alert_email(email, drug, pharmacy, price_entry)`: Render HTML template: "💊 {drug_name} is now ₹{price} at {pharmacy} — below your target of ₹{target_price}!"
   - `async send_push_notification(subscription_info, title, body, url)`: Call `pywebpush.webpush()` with VAPID keys. On 410 (expired) → delete subscription from DB.

3. **`app/services/alert_service.py`:**
   - `async create_alert(user_id, drug_id, target_price, channel, db) -> Alert`:
     - Check alert count limit: Plus=5, Family=unlimited
     - Raise `ALERT_LIMIT_REACHED` if exceeded
     - Insert into `alerts` table
   - `async get_user_alerts(user_id, db) -> list[Alert]`: Fetch active alerts for user
   - `async delete_alert(user_id, alert_id, db)`: Verify ownership, delete
   - `async evaluate_alerts(changed_drug_ids: list[UUID], db)`:
     - Query active alerts for the changed drug IDs
     - For each alert:
       - Skip if `last_triggered_at + 24h > now()` (cooldown)
       - Get lowest price for the drug from `drug_prices`
       - If `lowest_price <= target_price`:
         - If channel is "email" or "both": send email notification
         - If channel is "push" or "both": fetch user's push subscriptions, send push to each
         - Update `alert.last_triggered_at = now()`

4. **`app/repositories/alert_repo.py`:**
   ```python
   class AlertRepository:
       async def create(self, user_id, drug_id, target_price, channel) -> Alert: ...
       async def get_by_user(self, user_id) -> list[Alert]: ...
       async def get_active_for_drugs(self, drug_ids: list[UUID]) -> list[Alert]: ...
       async def count_active(self, user_id) -> int: ...
       async def delete(self, alert_id, user_id) -> bool: ...
   ```

5. **`app/routers/users.py`** — Alert endpoints (add to existing router):
   ```python
   @router.get("/api/v1/users/me/alerts")     # Requires Plus+ → list alerts
   @router.post("/api/v1/users/me/alerts")    # Requires Plus+ → create alert {drug_id, target_price, channel}
   @router.delete("/api/v1/users/me/alerts/{alert_id}")  # Delete alert
   ```

6. **Wire alert evaluation into ingestion pipeline** — Update `ingestion_service.py`:
   - After upserting prices and syncing Typesense, call `alert_service.evaluate_alerts(changed_drug_ids, db)`
   - This ensures alerts are evaluated on every price update

7. **VAPID key generation** (one-time setup):
   ```bash
   npx web-push generate-vapid-keys
   ```
   Store `VAPID_PRIVATE_KEY`, `VAPID_PUBLIC_KEY`, `VAPID_EMAIL` in `.env`

8. **Frontend — Alerts management** `frontend/src/app/dashboard/alerts/page.tsx`:
   - List of active alerts: drug name, target price, channel, created date
   - "Delete" button per alert
   - "Create Alert" button → modal with drug search + target price input + channel selector

9. **`components/AlertForm.tsx`** — Create alert form:
   - Drug selector (reuse SearchBar autocomplete)
   - Target price input (₹)
   - Channel radio: Email, Push, Both
   - Submit calls `POST /api/v1/users/me/alerts`

10. **Add "Set Price Alert" button to drug detail page** (Step 8):
    - On drug detail page, below price table: "🔔 Set Price Alert" button
    - Opens AlertForm modal pre-filled with current drug
    - Only visible to Plus+ users; free users see "Upgrade to set alerts"

**Tests:**
- `tests/unit/test_alert_service.py` — `test_create_alert_within_limit`, `test_create_alert_exceeds_limit_raises`, `test_evaluate_triggers_when_below_target`, `test_evaluate_skips_during_cooldown`, `test_evaluate_does_not_trigger_above_target`
- `tests/unit/test_notification_service.py` — Mock Resend + pywebpush: `test_send_email_calls_resend`, `test_send_push_calls_webpush`, `test_push_expired_subscription_deleted`
- `tests/integration/test_alerts_api.py` — `test_create_alert_plus_user`, `test_create_alert_free_user_returns_403`, `test_list_alerts`, `test_delete_alert`, `test_alert_limit_enforced`
- `tests/integration/test_alert_evaluation.py` — Seed drug + alert + price below target: verify notification sent (mock Resend), verify `last_triggered_at` updated

**Integration:**
Builds on Step 11's tier enforcement (alerts require Plus+), Step 10's auth, Step 7's ingestion pipeline (triggers evaluation), and Step 8's drug detail page (alert button). The notification service is also used by the subscription webhook (Step 11) for subscription event emails.

**Demo:**
- Log in as Plus user → visit drug detail → click "Set Price Alert"
- Set target price ₹50 for Paracetamol, channel "email"
- Alert appears in `/dashboard/alerts`
- Trigger a scraper run that ingests a price ≤ ₹50 for that drug
- Check email inbox → price alert email received: "💊 Paracetamol 500mg is now ₹45 at Jan Aushadhi"
- Alert `last_triggered_at` updated in DB
- Re-trigger ingestion within 24h → no duplicate notification (cooldown)

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-12-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(alerts): Add price alert system with email and push notifications

  - Alert CRUD API with tier-based limits (Plus: 5, Family: unlimited)
  - Alert evaluation job triggered after price ingestion
  - Email notifications via Resend API
  - Push notifications via pywebpush with VAPID
  - 24-hour cooldown to prevent duplicate alerts
  - Alert management UI and drug detail integration

  Completes Step 12 of implementation plan"
  ```

---

### Step 13: PWA + Push Notifications — Service Worker, Web Push, Offline Caching

**Objective:** Make the app a Progressive Web App: installable, with push notification support and basic offline caching. By the end, users can install MedCompare to their home screen, receive push notifications for price alerts, and view previously loaded pages offline.

**Implementation Guidance:**

1. **`frontend/public/manifest.json`** — PWA manifest per design Section 4.8.1:
   - `name`: "MedCompare — Medicine Price Comparison"
   - `short_name`: "MedCompare"
   - `display`: "standalone", `theme_color`: "#0d9488", `background_color`: "#ffffff"
   - Icons: 192x192 and 512x512 (create placeholder icons, replace with designed icons later)
   - `start_url`: "/", `orientation`: "portrait-primary"

2. **`frontend/public/sw.js`** — Service worker per design Section 4.8.2:
   - `install` event: cache static assets (`/`, `/manifest.json`, icons)
   - `activate` event: clean old caches
   - `fetch` event: network-first for `/api/` routes, cache-first for static assets
   - `push` event: parse JSON payload, call `self.registration.showNotification()` with title, body, icon, badge, tag, data.url
   - `notificationclick` event: close notification, open target URL via `clients.openWindow()`

3. **Register service worker** — In `frontend/src/app/layout.tsx`:
   ```typescript
   // Client component wrapper that registers SW on mount
   useEffect(() => {
     if ("serviceWorker" in navigator) {
       navigator.serviceWorker.register("/sw.js");
     }
   }, []);
   ```

4. **`frontend/src/hooks/usePush.ts`** — Push subscription management:
   - `subscribeToPush()`: call `registration.pushManager.subscribe()` with VAPID public key, send subscription to `POST /api/v1/push/subscribe`
   - `unsubscribeFromPush()`: unsubscribe from push manager, call `DELETE /api/v1/push/unsubscribe`
   - `isPushSupported()`: check `'PushManager' in window`
   - `isPushSubscribed()`: check `registration.pushManager.getSubscription()`

5. **`app/routers/push.py`** — Backend push subscription endpoints:
   ```python
   @router.post("/api/v1/push/subscribe")      # {endpoint, p256dh, auth} → 201
   @router.delete("/api/v1/push/unsubscribe")   # {endpoint} → 204
   ```

6. **`app/repositories/push_repo.py`:**
   ```python
   class PushRepository:
       async def create(self, user_id, endpoint, p256dh, auth) -> PushSubscription: ...
       async def get_by_user(self, user_id) -> list[PushSubscription]: ...
       async def delete_by_endpoint(self, endpoint) -> None: ...
   ```

7. **`components/PushPrompt.tsx`** — Push notification permission prompt:
   - Show banner: "Enable push notifications to get price drop alerts instantly"
   - "Enable" button calls `usePush().subscribeToPush()`
   - "Not now" dismisses (stored in localStorage to not re-show for 7 days)
   - Only shown to logged-in users who haven't subscribed yet

8. **Add `<link rel="manifest" href="/manifest.json">` to `layout.tsx`** and meta tags:
   ```html
   <meta name="theme-color" content="#0d9488" />
   <link rel="apple-touch-icon" href="/icons/icon-192x192.png" />
   ```

9. **Create PWA icons** — Generate 192x192 and 512x512 PNG icons (simple "MC" text on teal background as placeholder)

**Tests:**
- `tests/unit/test_push_repo.py` — `test_create_subscription`, `test_delete_by_endpoint`, `test_get_by_user`
- `tests/integration/test_push_api.py` — `test_subscribe_creates_record`, `test_unsubscribe_deletes_record`, `test_subscribe_requires_auth`
- `tests/unit/PushPrompt.test.tsx` — `test_shows_prompt_for_logged_in_user`, `test_hides_after_dismiss`, `test_hides_when_already_subscribed`
- Manual: Lighthouse PWA audit → score > 90

**Integration:**
Builds on Step 12's notification service (which sends push notifications via pywebpush). The push subscription endpoints store the browser's push subscription info that the notification service uses to deliver alerts. The service worker handles incoming push events and displays notifications.

**Demo:**
- Visit `https://medcompare.in` on mobile Chrome → "Add to Home Screen" prompt appears
- Install → app opens in standalone mode (no browser chrome)
- Log in → push notification prompt appears → click "Enable" → browser permission dialog → allow
- Trigger a price alert (from Step 12) → push notification appears on device
- Click notification → opens drug detail page
- Turn off network → previously visited pages load from cache
- Lighthouse audit: PWA score > 90, installable, service worker registered

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-13-complete.md`
- Git:
  ```bash
  git add frontend/ backend/ tests/
  git commit -m "feat(pwa): Add PWA support with push notifications and offline caching

  - Web app manifest with icons and standalone display
  - Service worker: cache-first static, network-first API, push handler
  - Push subscription flow with VAPID keys
  - Push notification prompt component
  - Offline caching for previously visited pages
  - Lighthouse PWA score > 90

  Completes Step 13 of implementation plan"
  ```

---

### Step 14: Saved Medicines + Family Profiles

**Objective:** Build the saved medicines feature (all tiers) and family profiles feature (Family tier only). Users can save medicines to their profile, and Family tier users can create family member profiles with per-member medicine lists. By the end, the user dashboard shows saved medicines and family management.

**Implementation Guidance:**

1. **`app/repositories/saved_medicine_repo.py`:**
   ```python
   class SavedMedicineRepository:
       async def save(self, user_id, drug_id, label=None) -> SavedMedicine: ...
       async def get_by_user(self, user_id) -> list[SavedMedicine]: ...  # JOIN drugs for drug details
       async def delete(self, user_id, saved_id) -> bool: ...
   ```

2. **`app/repositories/family_repo.py`:**
   ```python
   class FamilyRepository:
       async def create_member(self, user_id, name, relationship) -> FamilyMember: ...
       async def get_members(self, user_id) -> list[FamilyMember]: ...
       async def delete_member(self, user_id, member_id) -> bool: ...
       async def add_medicine(self, member_id, drug_id, label=None) -> FamilyMedicine: ...
       async def get_member_medicines(self, member_id) -> list[FamilyMedicine]: ...
       async def remove_medicine(self, member_id, medicine_id) -> bool: ...
   ```

3. **`app/routers/users.py`** — Add saved medicine + family endpoints:
   ```python
   # Saved medicines (all tiers)
   @router.get("/api/v1/users/me/saved")           # List saved medicines
   @router.post("/api/v1/users/me/saved")          # {drug_id, label?} → SavedMedicine
   @router.delete("/api/v1/users/me/saved/{id}")   # Remove saved medicine

   # Family (Family tier only)
   @router.get("/api/v1/users/me/family")                          # List family members
   @router.post("/api/v1/users/me/family")                         # {name, relationship} → FamilyMember
   @router.delete("/api/v1/users/me/family/{member_id}")           # Remove family member
   @router.get("/api/v1/users/me/family/{member_id}/medicines")    # List member's medicines
   @router.post("/api/v1/users/me/family/{member_id}/medicines")   # {drug_id, label?}
   @router.delete("/api/v1/users/me/family/{member_id}/medicines/{med_id}")
   ```
   - Family endpoints use `require_tier("family")`
   - Family member limit: 5 per user (raise `FAMILY_MEMBER_LIMIT` if exceeded)

4. **Frontend — Dashboard** `frontend/src/app/dashboard/page.tsx`:
   - Overview page: saved medicines count, active alerts count, subscription status
   - Quick links to alerts, family, subscription management

5. **Saved medicines section** on dashboard:
   - Grid of saved medicine cards: drug name, salt, label, "View" link, "Remove" button
   - "Add Medicine" button → search modal → save

6. **"Save" button on drug detail page** (Step 8):
   - Heart/bookmark icon on drug detail page
   - Toggle: save/unsave
   - Optional label input: "Mom's BP medicine"

7. **Frontend — Family page** `frontend/src/app/dashboard/family/page.tsx`:
   - List of family members as cards: name, relationship, medicine count
   - "Add Family Member" form: name + relationship dropdown (spouse, parent, child, sibling, other)
   - Click member → expand to show their medicines
   - "Add Medicine" per member → search modal → assign

8. **`components/FamilyMemberCard.tsx`:**
   - Member name, relationship badge
   - Expandable medicine list
   - "Add Medicine" and "Remove" actions

**Tests:**
- `tests/integration/test_saved_medicines_api.py` — `test_save_medicine`, `test_save_duplicate_returns_409`, `test_list_saved_medicines`, `test_delete_saved_medicine`, `test_save_requires_auth`
- `tests/integration/test_family_api.py` — `test_create_family_member`, `test_family_requires_family_tier`, `test_member_limit_at_5`, `test_add_medicine_to_member`, `test_list_member_medicines`, `test_delete_member_cascades_medicines`
- `tests/unit/FamilyMemberCard.test.tsx` — `test_renders_member_info`, `test_expands_medicine_list`

**Integration:**
Builds on Step 10's auth and Step 11's tier enforcement. Saved medicines are available to all authenticated users. Family features require Family tier (Step 11). The "Save" button is added to the drug detail page (Step 8). The dashboard page ties together saved medicines, alerts (Step 12), and subscription status (Step 11).

**Demo:**
- Log in → visit drug detail → click "Save" heart icon → medicine saved with optional label
- Visit `/dashboard` → see saved medicines grid with drug cards
- Upgrade to Family tier → visit `/dashboard/family`
- Add family member "Mom" (relationship: parent)
- Add "Metformin 500mg" to Mom's medicine list with label "Diabetes"
- View Mom's card → shows "Metformin 500mg — Diabetes"
- Remove a family member → their medicines are also removed

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-14-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(profiles): Add saved medicines and family profiles

  - Saved medicines API (all tiers) with save/unsave toggle
  - Family member management (Family tier, max 5 members)
  - Per-member medicine lists with labels
  - User dashboard with saved medicines, alerts, subscription overview
  - Save button on drug detail page
  - Family management UI with expandable member cards

  Completes Step 14 of implementation plan"
  ```

---

### Step 15: Affiliate Link Tracking

**Objective:** Implement affiliate link generation, click tracking, and a basic analytics view. Every "Buy" button on the price table redirects through a tracking endpoint that logs the click and redirects to the pharmacy's affiliate URL. By the end, all pharmacy clicks are tracked and affiliate URLs are generated from templates.

**Implementation Guidance:**

1. **`app/services/affiliate_service.py`:**
   - `async track_and_redirect(drug_id: UUID, pharmacy_id: UUID, user_id: UUID | None, db) -> str`:
     - Insert into `affiliate_clicks` table: `(user_id, drug_id, pharmacy_id, clicked_at=now())`
     - Fetch pharmacy's `affiliate_url_tmpl` from `pharmacies` table
     - Fetch drug's `source_url` from `drug_prices` table
     - If `affiliate_url_tmpl` exists: construct affiliate URL by replacing `{slug}` or `{url}` placeholders with drug-specific values
     - If no template: redirect to `source_url` directly
     - Return the final redirect URL

2. **`app/routers/affiliate.py`:**
   ```python
   @router.get("/api/v1/affiliate/click/{drug_id}/{pharmacy_id}")
   async def track_click(
       drug_id: UUID, pharmacy_id: UUID,
       user: User | None = Depends(get_optional_user),
       db = Depends(get_db),
   ):
       redirect_url = await affiliate_service.track_and_redirect(drug_id, pharmacy_id, user.id if user else None, db)
       return RedirectResponse(url=redirect_url, status_code=302)
   ```

3. **Update `PriceTable.tsx`** — Change "Buy" button href:
   - From: direct pharmacy URL
   - To: `/api/v1/affiliate/click/{drug_id}/{pharmacy_id}`
   - Add `target="_blank"` and `rel="noopener noreferrer"`

4. **Update pharmacy records** — Add `affiliate_url_tmpl` for each pharmacy:
   - Create Alembic migration or seed script update:
     ```python
     # Example templates
     {"1mg": "https://www.1mg.com/{slug}?utm_source=medcompare&utm_medium=affiliate"},
     {"Netmeds": "https://www.netmeds.com/{slug}?source=medcompare"},
     ```

5. **`app/repositories/affiliate_repo.py`:**
   ```python
   class AffiliateRepository:
       async def create_click(self, user_id, drug_id, pharmacy_id) -> AffiliateClick: ...
       async def get_clicks_summary(self, days=30) -> list[dict]: ...  # Aggregated by pharmacy, drug
       async def get_clicks_by_drug(self, drug_id, days=30) -> list[AffiliateClick]: ...
   ```

6. **Basic analytics endpoint** (for admin, prepared for Step 16):
   ```python
   @router.get("/api/v1/admin/affiliate/stats")  # Admin only
   # Returns: total clicks, clicks by pharmacy, clicks by drug, conversion funnel
   ```

**Tests:**
- `tests/unit/test_affiliate_service.py` — `test_track_inserts_click`, `test_constructs_affiliate_url_from_template`, `test_falls_back_to_source_url`, `test_anonymous_click_has_null_user`
- `tests/integration/test_affiliate_api.py` — `test_click_returns_302_redirect`, `test_click_tracked_in_db`, `test_click_with_auth_records_user_id`, `test_click_without_auth_records_null_user`

**Integration:**
Builds on Step 8's PriceTable component. The "Buy" buttons now route through the affiliate tracking endpoint instead of linking directly. Click data feeds into the admin analytics (Step 16).

**Demo:**
- Visit drug detail page → click "Buy at 1mg" button
- Browser redirects to 1mg product page via affiliate URL
- Check DB: `SELECT * FROM affiliate_clicks ORDER BY clicked_at DESC LIMIT 1;` → shows the click record
- Click as logged-in user → `user_id` populated
- Click as anonymous → `user_id` is NULL

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-15-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(affiliate): Add affiliate link tracking with click analytics

  - Affiliate click tracking endpoint with 302 redirect
  - URL construction from pharmacy affiliate templates
  - Click recording with optional user attribution
  - Buy buttons routed through tracking endpoint
  - Admin analytics endpoint for click summaries

  Completes Step 15 of implementation plan"
  ```

---

### Step 16: Admin Dashboard — Scraper Health, Data Freshness, Normalization Review

**Objective:** Build the admin dashboard with scraper health monitoring, data freshness SLA tracking, manual scraper triggers, and the drug normalization review queue. By the end, an admin can monitor system health and resolve unmatched drugs.

**Implementation Guidance:**

1. **`app/routers/admin.py`** — Expand admin endpoints:
   ```python
   @router.get("/api/v1/admin/scrapers/status")       # Scraper run history + health
   @router.post("/api/v1/admin/scrapers/{source}/trigger")  # (already exists from Step 7)
   @router.get("/api/v1/admin/data-freshness")         # Per-source freshness metrics
   @router.get("/api/v1/admin/normalization/queue")    # Drugs with needs_review=true
   @router.post("/api/v1/admin/normalization/resolve") # Map unmatched drug to existing drug
   @router.get("/api/v1/admin/affiliate/stats")        # (from Step 15)
   ```

2. **Admin auth** — Simple approach for MVP:
   - Add `is_admin` boolean column to `users` table (Alembic migration)
   - Create `require_admin` dependency: check `user.is_admin == True`, raise 403 otherwise
   - Set admin flag manually in DB for the first admin user

3. **`GET /api/v1/admin/scrapers/status`:**
   - Query `scraper_runs` table, group by source
   - For each source: last run time, status, items scraped/ingested/failed, error message
   - Calculate health: "healthy" if last run completed within expected schedule, "stale" if overdue, "failed" if last run failed

4. **`GET /api/v1/admin/data-freshness`:**
   - For each pharmacy: `SELECT MAX(scraped_at) FROM drug_prices WHERE pharmacy_id = ?`
   - Compare against SLA: online pharmacies < 24h, Jan Aushadhi < 7d, NPPA < 30d
   - Return: `{pharmacy, last_updated, sla_hours, is_fresh: bool}`

5. **`GET /api/v1/admin/normalization/queue`:**
   - Query `drugs WHERE needs_review = true` with pagination
   - For each: show raw name, source, created_at, suggested matches (top 3 fuzzy matches from existing drugs)

6. **`POST /api/v1/admin/normalization/resolve`:**
   - Body: `{unmatched_drug_id, target_drug_id}` — merge unmatched into existing drug
   - Actions: move all `drug_prices` and `drug_aliases` from unmatched to target, delete unmatched drug record, set `needs_review=false`
   - Or: `{unmatched_drug_id, action: "approve"}` — mark as legitimate new drug, set `needs_review=false`

7. **Frontend — Admin page** `frontend/src/app/admin/page.tsx`:
   - Protected: only visible to admin users
   - Sections:
     - **Scraper Health**: table of sources with status badges (green/yellow/red), last run time, item counts, "Trigger" button per source
     - **Data Freshness**: table of pharmacies with freshness status and SLA compliance
     - **Normalization Queue**: list of unmatched drugs with "Resolve" and "Approve" actions
     - **Affiliate Stats**: total clicks, clicks by pharmacy chart, top clicked drugs

8. **Scraper trigger UI** — "Trigger" button calls `POST /api/v1/admin/scrapers/{source}/trigger` and shows loading state

9. **Normalization resolve UI:**
   - For each unmatched drug: show raw name, suggested matches as dropdown
   - "Map to existing" button → select target drug → confirm → POST resolve
   - "Approve as new" button → confirm → POST resolve with action=approve

**Tests:**
- `tests/integration/test_admin_api.py` — `test_scraper_status_returns_sources`, `test_data_freshness_calculates_sla`, `test_normalization_queue_returns_unreviewed`, `test_resolve_merges_drug`, `test_resolve_approves_new_drug`, `test_admin_endpoints_require_admin_role`, `test_non_admin_returns_403`

**Integration:**
Builds on Step 7's scraper_runs table, Step 6's normalization (needs_review flag), Step 15's affiliate clicks, and Step 10's auth. The admin dashboard provides operational visibility into all data pipeline components.

**Demo:**
- Log in as admin → visit `/admin`
- Scraper health table shows: Jan Aushadhi (last run: 2 days ago, healthy), NPPA (last run: 15 days ago, healthy)
- Data freshness: Jan Aushadhi prices are 2 days old (within 7-day SLA ✅)
- Click "Trigger" on Jan Aushadhi → loading spinner → "Triggered successfully"
- Normalization queue shows 50 unmatched drugs
- Click "Resolve" on "CROCIN ADVANCE 500MG" → dropdown suggests "Paracetamol 500mg" → confirm → drug merged
- Queue count decreases to 49

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-16-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ tests/
  git commit -m "feat(admin): Add admin dashboard with scraper health and normalization queue

  - Scraper health monitoring with status badges
  - Data freshness SLA tracking per pharmacy source
  - Manual scraper trigger from UI
  - Drug normalization review queue with resolve/approve actions
  - Affiliate click analytics summary
  - Admin role enforcement

  Completes Step 16 of implementation plan"
  ```

---

### Step 17: E2E Test Suite — Playwright Tests for All Critical Flows

**Objective:** Write comprehensive Playwright E2E tests covering all critical user flows: search, drug detail, auth, subscription, alerts, saved medicines, family profiles, pharmacy locator, and PWA. By the end, a full E2E suite runs in CI and validates the entire application stack.

**Implementation Guidance:**

1. **Install Playwright in frontend:**
   ```bash
   cd frontend
   npm install -D @playwright/test
   npx playwright install chromium
   ```

2. **`frontend/playwright.config.ts`** per design Section 9.4.1:
   - `testDir`: `./tests/e2e`
   - `timeout`: 30,000ms, `retries`: 1
   - `baseURL`: `http://localhost:3000`
   - `screenshot`: `only-on-failure`, `trace`: `on-first-retry`
   - Single project: `chromium` (required for service worker testing)
   - `webServer`: `npm run dev` on port 3000

3. **Auth setup** — `tests/e2e/auth.setup.ts`:
   - Register a test user, save `storageState` to `tests/e2e/.auth/user.json`
   - Register a Plus user (manually set tier in test DB), save to `tests/e2e/.auth/plus-user.json`
   - Register a Family user, save to `tests/e2e/.auth/family-user.json`

4. **Test seed script** — `scripts/seed_e2e_data.py`:
   - Insert 100 drugs (including DPCO-scheduled ones), 5 pharmacies, price data
   - Insert test users at each tier
   - Run before E2E suite: `python scripts/seed_e2e_data.py`

5. **E2E test files:**

   **`tests/e2e/search.spec.ts`:**
   - `test_search_and_view_drug` — Home → type query → autocomplete → click result → drug detail page with prices
   - `test_search_pagination` — Search → verify 20 results → click Next → page 2 loads
   - `test_search_no_results` — Search nonsense → "No medicines found" message
   - `test_search_typo_tolerance` — Search "parcetamol" → returns paracetamol results

   **`tests/e2e/drug-detail.spec.ts`:**
   - `test_price_table_sorted_ascending` — Verify prices sorted cheapest first
   - `test_nppa_ceiling_flag` — Search DPCO drug → NPPA badge visible, ceiling price shown
   - `test_generic_alternatives` — Alternatives section shows drugs with same salt, savings %
   - `test_free_tier_price_limit` — Anonymous user sees max 3 prices + upgrade CTA

   **`tests/e2e/auth.spec.ts`:**
   - `test_register_and_login` — Register → logout → login → dashboard accessible
   - `test_login_invalid_credentials` — Wrong password → error message
   - `test_protected_route_redirects` — Visit `/dashboard` without auth → redirect to login

   **`tests/e2e/subscription.spec.ts`:**
   - `test_pricing_page_displays_plans` — Three plan cards visible with correct prices
   - `test_tier_upgrade_unlocks_features` — Plus user can access price history (mock Razorpay checkout)

   **`tests/e2e/alerts.spec.ts`:**
   - `test_create_and_delete_alert` — Plus user → drug detail → set alert → appears in dashboard → delete
   - `test_alert_requires_plus` — Free user → "Upgrade" CTA instead of alert form

   **`tests/e2e/saved-medicines.spec.ts`:**
   - `test_save_and_unsave_medicine` — Save drug → appears in dashboard → unsave → removed

   **`tests/e2e/family.spec.ts`:**
   - `test_create_family_member_and_add_medicine` — Family user → add member → add medicine → visible in member card

   **`tests/e2e/pharmacy.spec.ts`:**
   - `test_pharmacy_locator_loads_map` — Navigate to pharmacies → mock geolocation → map renders with markers

   **`tests/e2e/pwa.spec.ts`:**
   - `test_manifest_is_valid` — Verify manifest.json loads and has required fields
   - `test_service_worker_registered` — Verify SW is registered after page load

6. **GitHub Actions CI** — `.github/workflows/e2e.yml`:
   ```yaml
   name: E2E Tests
   on: [push, pull_request]
   jobs:
     e2e:
       runs-on: ubuntu-latest
       services:
         postgres: { image: 'timescale/timescaledb:latest-pg16', ... }
       steps:
         - uses: actions/checkout@v4
         - uses: actions/setup-python@v5
         - uses: actions/setup-node@v4
         - run: pip install -r backend/requirements.txt
         - run: cd frontend && npm ci
         - run: npx playwright install chromium
         - run: python scripts/seed_e2e_data.py
         - run: cd frontend && npx playwright test
         - uses: actions/upload-artifact@v4
           if: failure()
           with: { name: playwright-report, path: frontend/playwright-report/ }
   ```

**Tests:**
This step IS the tests. Target: ~20 E2E tests covering all critical paths.

**Integration:**
Tests the entire stack end-to-end: frontend (Step 5) → API (Steps 4, 8, 10-14) → database (Step 2) → search (Step 4). Uses test data seeded by the seed script.

**Demo:**
- Run `cd frontend && npx playwright test` → all ~20 tests pass
- Run `npx playwright test --ui` → visual test runner shows each test with screenshots
- GitHub Actions CI runs E2E tests on every push → green checkmark
- On failure: Playwright report with screenshots and traces uploaded as artifact

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-17-complete.md`
- Git:
  ```bash
  git add frontend/tests/ frontend/playwright.config.ts scripts/ .github/
  git commit -m "test(e2e): Add Playwright E2E test suite for all critical flows

  - 20+ E2E tests covering search, auth, subscription, alerts, PWA
  - Auth setup with storageState for tier-specific testing
  - Test data seed script for reproducible test environment
  - GitHub Actions CI workflow for automated E2E runs
  - Screenshot and trace capture on failure

  Completes Step 17 of implementation plan"
  ```

---

### Step 18: Production Hardening — Rate Limiting, Security, Backups, Monitoring

**Objective:** Harden the application for production: implement Redis-based rate limiting, configure CORS and security headers, set up automated database backups, add health monitoring, and optimize performance. By the end, the application is production-ready with security best practices and operational resilience.

**Implementation Guidance:**

1. **`app/utils/rate_limiter.py`** — Redis sliding window rate limiter:
   - `async check_rate_limit(key: str, limit: int, window: int) -> bool`:
     - Use Redis sorted sets: `ZREMRANGEBYSCORE` (remove expired) → `ZADD` (add current) → `ZCARD` (count) → `EXPIRE` (set TTL)
     - Return `True` if under limit, `False` if exceeded
   - Rate limit tiers per design Section 8.4:
     - Global: 100 req/min per IP
     - Search: 30 req/min
     - Auth: 5 req/5min
     - Webhook: 50 req/min
     - Admin: 10 req/min

2. **Rate limiting middleware** — `app/middleware/rate_limit.py`:
   - FastAPI middleware that extracts client IP from `X-Forwarded-For` (Cloudflare) or `request.client.host`
   - Check global rate limit on every request
   - Check endpoint-specific limits based on route prefix
   - Return 429 with `Retry-After` header when exceeded

3. **CORS configuration** — Update `app/main.py`:
   ```python
   app.add_middleware(CORSMiddleware,
       allow_origins=["https://medcompare.in", "https://www.medcompare.in"],
       allow_credentials=True,
       allow_methods=["GET", "POST", "PUT", "DELETE"],
       allow_headers=["Authorization", "Content-Type"],
   )
   ```
   - Add `http://localhost:3000` only when `settings.environment == "development"`

4. **Security headers** — Add via FastAPI middleware or nginx:
   - `X-Frame-Options: DENY`
   - `X-Content-Type-Options: nosniff`
   - `X-XSS-Protection: 1; mode=block`
   - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
   - `Content-Security-Policy: default-src 'self'; script-src 'self' https://checkout.razorpay.com https://maps.googleapis.com; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; connect-src 'self' https://api.medcompare.in`
   - `Referrer-Policy: strict-origin-when-cross-origin`
   - `Permissions-Policy: camera=(), microphone=(), geolocation=(self)`

5. **Database backup automation** — `scripts/backup.sh`:
   - Daily `pg_dump` compressed with gzip
   - Upload to OCI Object Storage via `oci` CLI
   - 30-day retention with automatic cleanup
   - Add to crontab: `0 3 * * * /home/ubuntu/medcompare/scripts/backup.sh`

6. **Health monitoring** — Expand `GET /health` endpoint:
   ```python
   @app.get("/health")
   async def health(db = Depends(get_db)):
       checks = {
           "database": await check_db(db),
           "redis": await check_redis(),
           "typesense": await check_typesense(),
       }
       all_healthy = all(checks.values())
       return JSONResponse(
           status_code=200 if all_healthy else 503,
           content={"status": "ok" if all_healthy else "degraded", "checks": checks}
       )
   ```
   - Set up Cloudflare health check to ping `/health` every 5 minutes
   - Configure Cloudflare notification on health check failure (email alert)

7. **Performance optimization:**
   - **Database**: Add `EXPLAIN ANALYZE` for slow queries, ensure all query patterns have covering indexes
   - **Connection pooling**: Verify `pool_size=20, max_overflow=10` is appropriate under load
   - **Redis**: Set `maxmemory 512mb` and `maxmemory-policy allkeys-lru` in Redis config
   - **Typesense**: Verify memory usage stays under 2 GB allocation
   - **Nginx**: Enable gzip compression, set `client_max_body_size 10m`, configure `proxy_cache` for static API responses
   - **Frontend**: Verify Next.js bundle size, enable image optimization, check Core Web Vitals

8. **Error tracking** — Add structured logging:
   - Use Python `logging` with JSON formatter
   - Log all unhandled exceptions with request context (path, method, user_id)
   - Log scraper failures, normalization failures, payment failures
   - Store logs in `/var/log/medcompare/` with logrotate

9. **DPDP Act compliance endpoints:**
   - `DELETE /api/v1/users/me` — Delete all user data (cascading deletes)
   - `GET /api/v1/users/me/data-export` — Export all user data as JSON
   - Privacy policy page at `/privacy`

10. **Final security audit checklist:**
    - [ ] No secrets in code or git history
    - [ ] All env vars documented in `.env.example`
    - [ ] `pip-audit` shows no critical vulnerabilities
    - [ ] `npm audit` shows no critical vulnerabilities
    - [ ] CORS restricted to production domains
    - [ ] Rate limiting active on all endpoints
    - [ ] Razorpay webhook signature verification tested
    - [ ] JWT RS256 keys are 2048-bit
    - [ ] Refresh tokens stored hashed in DB
    - [ ] SQL injection: all queries use parameterized statements
    - [ ] XSS: CSP header configured, Next.js auto-escaping verified

**Tests:**
- `tests/unit/test_rate_limiter.py` — `test_under_limit_allows`, `test_over_limit_blocks`, `test_window_expiry_resets`, `test_different_keys_independent`
- `tests/integration/test_rate_limiting.py` — `test_global_rate_limit_returns_429`, `test_auth_rate_limit_stricter`
- `tests/integration/test_health.py` — `test_health_returns_200_when_all_healthy`, `test_health_returns_503_when_db_down`
- `tests/integration/test_security.py` — `test_cors_rejects_unknown_origin`, `test_security_headers_present`, `test_user_deletion_cascades`
- Run `pip-audit` and `npm audit` as part of CI

**Integration:**
This is the final step that hardens everything built in Steps 1-16. Rate limiting protects all API endpoints. Security headers are applied globally. Backups protect the database. Monitoring ensures uptime. The DPDP compliance endpoints complete the user data lifecycle.

**Demo:**
- `curl -I https://api.medcompare.in/health` → 200 with `{"status": "ok", "checks": {"database": true, "redis": true, "typesense": true}}`
- Rapid-fire 101 requests → 101st returns 429 with `Retry-After` header
- `curl -I https://api.medcompare.in/api/v1/search?q=test` → response includes `X-Frame-Options`, `X-Content-Type-Options`, `Strict-Transport-Security` headers
- CORS: `curl -H "Origin: https://evil.com" ...` → no `Access-Control-Allow-Origin` header
- Backup: `ls /home/ubuntu/medcompare/backups/` → daily backup files
- OCI Object Storage: backup files uploaded with 30-day retention
- `pip-audit` → no critical vulnerabilities
- `npm audit` → no critical vulnerabilities
- Lighthouse performance score > 80, accessibility score > 90

**Checkpoint:**
- Notes: `medicine-engine/planning/implementation/checkpoint-step-18-complete.md`
- Git:
  ```bash
  git add backend/ frontend/ scripts/ nginx/ .github/ tests/
  git commit -m "feat(hardening): Add rate limiting, security headers, backups, and monitoring

  - Redis sliding window rate limiter (global + per-endpoint)
  - CORS restricted to production domains
  - Security headers: CSP, HSTS, X-Frame-Options, etc.
  - Automated daily database backups to OCI Object Storage
  - Health endpoint with dependency checks
  - Structured JSON logging with logrotate
  - DPDP Act compliance: data export and deletion endpoints
  - Security audit checklist verified

  Completes Step 18 of implementation plan"
  ```

---

## Summary

| Phase | Steps | Key Deliverables |
|-------|-------|-----------------|
| **Phase 1 — Foundation** | 1–5 | Infrastructure, database, drug catalog, search API, frontend with live search |
| **Phase 2 — Core Price Comparison** | 6–9 | Normalization engine, scraping pipeline, price comparison UI, pharmacy locator |
| **Phase 3 — Users & Monetization** | 10–14 | Auth, subscriptions, price alerts, PWA, saved medicines, family profiles |
| **Phase 4 — Polish & Scale** | 15–18 | Affiliate tracking, admin dashboard, E2E tests, production hardening |

Each step produces a working, demoable increment. No orphaned code — every step integrates with previous steps and is immediately usable.

**Estimated timeline:** 8–12 weeks for a single developer working full-time, with Steps 1-5 taking ~2 weeks, Steps 6-9 taking ~3 weeks, Steps 10-14 taking ~3 weeks, and Steps 15-18 taking ~2 weeks.
