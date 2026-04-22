# Task: Drug ORM Models

## Description
Create `app/models/drug.py` with four SQLAlchemy ORM models — `Drug`, `DrugAlias`, `DrugPrice`, and `PriceHistory` — covering the core drug and pricing data. `PriceHistory` is defined without a primary key (it becomes a TimescaleDB hypertable in the migration). All UUIDs use `gen_random_uuid()` server defaults and all timestamps use `TIMESTAMPTZ`.

## Background
The drug-related tables form the heart of the price comparison engine. `Drug` stores canonical drug information including DPCO/NPPA regulatory fields. `DrugAlias` supports fuzzy matching by linking multiple names to a single drug. `DrugPrice` holds the latest scraped price per drug-pharmacy pair. `PriceHistory` is an append-only time-series table that will be converted to a TimescaleDB hypertable for efficient range queries and automatic retention.

## Technical Requirements
1. Create `backend/app/models/drug.py` with the following models:

2. **`Drug`** model (`drugs` table):
   - `id`: `UUID(as_uuid=True)`, primary_key, `server_default=text("gen_random_uuid()")`
   - `canonical_name`: `String(255)`, nullable=False, indexed
   - `brand_name`: `String(255)`, nullable=True
   - `salt_composition`: `Text`, nullable=True
   - `dosage_form`: `String(100)`, nullable=True (e.g., tablet, syrup, injection)
   - `strength`: `String(100)`, nullable=True (e.g., "500mg", "10ml")
   - `manufacturer`: `String(255)`, nullable=True
   - `is_generic`: `Boolean`, server_default=text("false")
   - `dpco_scheduled`: `Boolean`, server_default=text("false")
   - `nppa_ceiling_price`: `Numeric(10, 2)`, nullable=True
   - `rxnorm_cui`: `String(20)`, nullable=True, indexed
   - `needs_review`: `Boolean`, server_default=text("false")
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `updated_at`: `DateTime(timezone=True)`, server_default=text("now()"), onupdate=text("now()")
   - Relationships: `aliases` → DrugAlias, `prices` → DrugPrice

3. **`DrugAlias`** model (`drug_aliases` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `drug_id`: UUID FK → `drugs.id`, nullable=False, indexed
   - `alias_name`: `String(255)`, nullable=False
   - `source`: `String(50)`, nullable=False (e.g., "1mg", "pharmeasy", "manual")
   - `created_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `UniqueConstraint("drug_id", "alias_name", "source", name="uq_drug_alias_source")`

4. **`DrugPrice`** model (`drug_prices` table):
   - `id`: UUID PK with `gen_random_uuid()`
   - `drug_id`: UUID FK → `drugs.id`, nullable=False
   - `pharmacy_id`: UUID FK → `pharmacies.id`, nullable=False
   - `price`: `Numeric(10, 2)`, nullable=False
   - `mrp`: `Numeric(10, 2)`, nullable=True
   - `discount_pct`: `Numeric(5, 2)`, nullable=True
   - `in_stock`: `Boolean`, server_default=text("true")
   - `source_url`: `Text`, nullable=True
   - `normalization_confidence`: `Numeric(3, 2)`, nullable=True
   - `scraped_at`: `DateTime(timezone=True)`, server_default=text("now()")
   - `UniqueConstraint("drug_id", "pharmacy_id", name="uq_drug_pharmacy_price")`
   - Composite index on `(drug_id, pharmacy_id)`

5. **`PriceHistory`** model (`price_history` table):
   - **No primary key** — this table becomes a TimescaleDB hypertable.
   - `drug_id`: UUID FK → `drugs.id`, nullable=False
   - `pharmacy_id`: UUID FK → `pharmacies.id`, nullable=False
   - `price`: `Numeric(10, 2)`, nullable=False
   - `mrp`: `Numeric(10, 2)`, nullable=True
   - `recorded_at`: `DateTime(timezone=True)`, server_default=text("now()"), nullable=False
   - Use `__table_args__` to set `{"implicit_returning": False}` (required for tables without PK in SQLAlchemy).
   - Index on `(drug_id, recorded_at DESC)`

6. All imports from `sqlalchemy` and `sqlalchemy.dialects.postgresql` (for `UUID`).

7. Create `backend/tests/test_models_drug.py`:
   - Test that each model's `__tablename__` is correct.
   - Test that `Drug` has expected column names.
   - Test that `PriceHistory` has no primary key columns.

## Dependencies
- Task 2 (Database Engine + Session Factory) — `Base` from `app.models.database`.

## Implementation Approach

### Files to create
| Action | Path |
|--------|------|
| Create | `backend/app/models/drug.py` |
| Create | `backend/tests/test_models_drug.py` |

### Code patterns
- All models inherit from `Base` (imported from `app.models.database`).
- UUID columns: `mapped_column(UUID(as_uuid=True), primary_key=True, server_default=text("gen_random_uuid()"))`.
- Timestamp columns: `mapped_column(DateTime(timezone=True), server_default=text("now()"))`.
- Foreign keys reference table names (e.g., `ForeignKey("drugs.id")`).
- `PriceHistory` uses `__table_args__ = (Index("ix_price_history_drug_time", "drug_id", desc("recorded_at")), {"implicit_returning": False})`.

### Example test — `tests/test_models_drug.py`
```python
from app.models.drug import Drug, DrugAlias, DrugPrice, PriceHistory

def test_drug_tablename():
    assert Drug.__tablename__ == "drugs"

def test_drug_columns():
    cols = {c.name for c in Drug.__table__.columns}
    assert "canonical_name" in cols
    assert "dpco_scheduled" in cols

def test_price_history_no_pk():
    pk_cols = [c for c in PriceHistory.__table__.columns if c.primary_key]
    assert len(pk_cols) == 0
```

## Acceptance Criteria

### Scenario: Drug model has all required columns
**Given** the `Drug` model is defined in `app/models/drug.py`
**When** the model's `__table__.columns` are inspected
**Then** all 14 columns (id, canonical_name, brand_name, salt_composition, dosage_form, strength, manufacturer, is_generic, dpco_scheduled, nppa_ceiling_price, rxnorm_cui, needs_review, created_at, updated_at) are present

### Scenario: DrugAlias unique constraint
**Given** the `DrugAlias` model
**When** its constraints are inspected
**Then** a unique constraint named `uq_drug_alias_source` exists on (drug_id, alias_name, source)

### Scenario: PriceHistory has no primary key
**Given** the `PriceHistory` model
**When** its primary key columns are inspected
**Then** the list is empty

### Scenario: DrugPrice has composite unique constraint
**Given** the `DrugPrice` model
**When** its constraints are inspected
**Then** a unique constraint named `uq_drug_pharmacy_price` exists on (drug_id, pharmacy_id)

### Scenario: Unit tests pass
**Given** `backend/tests/test_models_drug.py`
**When** `pytest backend/tests/test_models_drug.py` is run
**Then** all tests pass with exit code 0

## Metadata
- **Complexity**: Medium
- **Labels**: backend, models, orm, drug, step-02
- **Required Skills**: Python, SQLAlchemy ORM, PostgreSQL, UUID
